import unittest
from fastapi import HTTPException
from hashlib import sha256
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4
from datetime import datetime, timedelta, timezone

from httpx import ASGITransport, AsyncClient

from app.config import settings
from app.auth import Principal
from app.database import get_session
from app.main import app
from app.models import Answer, Attempt, AttemptState, Course, Enrollment, PublishState, Question, Quiz, QuizGeneration, Role
from app.schemas.quiz import GeneratedQuizResponse, QuizResponse
from app.models import Material, MaterialChunk


class ApiBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        self.session = Mock()
        app.dependency_overrides[get_session] = lambda: self.session

    async def asyncTearDown(self):
        await self.client.aclose()
        app.dependency_overrides.pop(get_session, None)

    async def test_health_is_public(self):
        response = await self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    async def test_student_attempt_start_resume_submit_and_progress_routes(self):
        student = Principal(uuid4(), Role.student, "Student")
        course = Course(owner_id=uuid4(), title="Algorithms", status=PublishState.published)
        quiz = Quiz(course_id=course.id, title="Trees", duration_seconds=600, status=PublishState.published)
        question = Question(
            quiz_id=quiz.id,
            prompt="Which structure is hierarchical?",
            options=[{"id": "0", "text": "Tree"}, {"id": "1", "text": "Queue"}, {"id": "2", "text": "Stack"}, {"id": "3", "text": "Array"}],
            correct_option_id="0",
            source_chunk_id=uuid4(),
            source_excerpt="Trees are hierarchical.",
            approved=True,
        )
        attempt = Attempt(
            student_id=student.id,
            quiz_id=quiz.id,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
            question_order=[str(question.id)],
            option_order={str(question.id): ["0", "1", "2", "3"]},
        )
        self.session.get.side_effect = [quiz, course, quiz, course, course]

        def result(first=None, all_rows=None):
            query = Mock()
            query.first.return_value = first
            query.all.return_value = all_rows or []
            return query

        self.session.exec.side_effect = [
            result(first=object()), result(), result(all_rows=[question]), result(all_rows=[question]),
            result(first=object()), result(first=attempt), result(all_rows=[question]),
            result(first=attempt), result(all_rows=[question]),
            result(all_rows=[Enrollment(student_id=student.id, course_id=course.id)]),
            result(all_rows=[quiz.id]), result(all_rows=[attempt.id]),
        ]
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", return_value=student),
            patch("app.controllers.attempts.shuffled_order", return_value=([str(question.id)], {str(question.id): ["0", "1", "2", "3"]})),
            patch("app.controllers.attempts.score_submission", return_value=(1, [(question.id, "0")])),
        ):
            headers = {"Authorization": "Bearer test-token"}
            started = await self.client.post(f"/api/quizzes/{quiz.id}/attempts", headers=headers)
            resumed = await self.client.post(f"/api/quizzes/{quiz.id}/attempts", headers=headers)
            submitted = await self.client.post(
                f"/api/attempts/{attempt.id}/submit", headers=headers,
                json={"answers": [{"question_id": str(question.id), "selected_option_id": "0"}]},
            )
            progress = await self.client.get("/api/student/progress", headers=headers)

        self.assertEqual(started.status_code, 200)
        self.assertEqual(started.json()["questions"][0]["id"], str(question.id))
        self.assertNotIn("correct_option_id", started.json()["questions"][0])
        self.assertEqual(resumed.status_code, 200)
        self.assertEqual(resumed.json()["id"], str(attempt.id))
        self.assertEqual(submitted.status_code, 200)
        self.assertEqual(submitted.json()["score"], 1)
        answer = next(call.args[0] for call in self.session.add.call_args_list if isinstance(call.args[0], Answer))
        self.assertEqual(answer.selected_option_id, "0")
        self.assertEqual(progress.status_code, 200)
        self.assertEqual(progress.json()[0]["submitted_quizzes"], 1)

    async def test_expired_attempt_cannot_submit_and_other_student_cannot_read(self):
        student = Principal(uuid4(), Role.student, "Student")
        attempt = Attempt(
            student_id=student.id, quiz_id=uuid4(), expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
            question_order=[], option_order={}, status=AttemptState.expired,
        )
        self.session.exec.side_effect = [Mock(first=Mock(return_value=None)), Mock(first=Mock(return_value=attempt))]
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", side_effect=[Principal(uuid4(), Role.student, "Other"), student]),
        ):
            path = f"/api/attempts/{attempt.id}"
            headers = {"Authorization": "Bearer test-token"}
            wrong_owner = await self.client.get(path, headers=headers)
            expired = await self.client.post(
                f"/api/attempts/{attempt.id}/submit", headers=headers, json={"answers": []}
            )

        self.assertEqual(wrong_owner.status_code, 404)
        self.assertEqual(expired.status_code, 409)

    async def test_course_members_are_visible_only_to_the_owner(self):
        owner = Principal(uuid4(), Role.instructor, "Owner")
        course = Course(owner_id=owner.id, title="Course")
        student_id = uuid4()
        self.session.get.return_value = course
        self.session.exec.return_value.all.return_value = [
            (student_id, "Student", datetime.now(timezone.utc))
        ]
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", side_effect=[
                owner,
                Principal(uuid4(), Role.instructor, "Other instructor"),
                Principal(student_id, Role.student, "Student"),
            ]),
        ):
            path = f"/api/courses/{course.id}/members"
            headers = {"Authorization": "Bearer test-token"}
            allowed = await self.client.get(path, headers=headers)
            other = await self.client.get(path, headers=headers)
            student = await self.client.get(path, headers=headers)

        self.assertEqual(allowed.status_code, 200)
        self.assertEqual(allowed.json()["count"], 1)
        self.assertEqual(allowed.json()["members"][0]["student_id"], str(student_id))
        self.assertEqual(other.status_code, 404)
        self.assertEqual(student.status_code, 403)
        self.session.exec.assert_called_once()
        self.assertIn("enrollment.left_at IS NULL", str(self.session.exec.call_args.args[0]))

    async def test_api_requires_bearer_token(self):
        response = await self.client.get("/api/me")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["detail"], "Bearer token required")

    async def test_student_is_denied_instructor_dashboard(self):
        student = Principal(uuid4(), Role.student, "Student")
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", return_value=student),
        ):
            response = await self.client.get(
                "/api/instructor/dashboard",
                headers={"Authorization": "Bearer test-token"},
            )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["detail"], "Insufficient role")

    async def test_course_creation_returns_stable_instructor_only_passkey(self):
        instructor = Principal(uuid4(), Role.instructor, "Instructor")
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", return_value=instructor),
        ):
            created = await self.client.post(
                "/api/courses",
                headers={"Authorization": "Bearer test-token"},
                json={"title": "Biology", "description": "Foundations"},
            )

        self.assertEqual(created.status_code, 201)
        passkey = created.json()["passkey"]
        self.assertRegex(passkey, r"^AST-[A-HJ-NP-Z2-9]{10}$")
        course = self.session.add.call_args.args[0]
        self.assertEqual(course.passkey, passkey)

    async def test_catalog_does_not_expose_course_passkeys(self):
        student = Principal(uuid4(), Role.student, "Student")
        course = Course(owner_id=uuid4(), title="Biology", status=PublishState.published)
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", return_value=student),
        ):
            self.session.exec.return_value.all.return_value = [course]
            response = await self.client.get(
                "/api/courses",
                headers={"Authorization": "Bearer test-token"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("passkey", response.json()[0])

    async def test_student_must_send_course_passkey_to_enroll(self):
        student = Principal(uuid4(), Role.student, "Student")
        course = Course(
            id=uuid4(),
            owner_id=uuid4(),
            title="Biology",
            status=PublishState.published,
            passkey="AST-ABCDEFGHJK",
            passkey_hash=sha256(b"AST-ABCDEFGHJK").hexdigest(),
        )
        self.session.get.return_value = course
        self.session.exec.return_value.first.return_value = None
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", return_value=student),
        ):
            rejected = await self.client.post(
                f"/api/courses/{course.id}/enroll",
                headers={"Authorization": "Bearer test-token"},
                json={"passkey": "AST-AAAAAAAAB2"},
            )
            enrolled = await self.client.post(
                f"/api/courses/{course.id}/enroll",
                headers={"Authorization": "Bearer test-token"},
                json={"passkey": course.passkey},
            )

        self.assertEqual(rejected.status_code, 403)
        self.assertEqual(enrolled.status_code, 201)

    async def test_student_is_denied_ai_quiz_generation(self):
        student = Principal(uuid4(), Role.student, "Student")
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", return_value=student),
        ):
            response = await self.client.post(
                "/api/v1/quizzes/generate",
                headers={"Authorization": "Bearer test-token"},
                data={"course_id": str(uuid4())},
                files={"file": ("lesson.txt", b"source", "text/plain")},
            )

        self.assertEqual(response.status_code, 403)

    async def test_instructor_generation_returns_validated_quiz(self):
        instructor = Principal(uuid4(), Role.instructor, "Instructor")
        quiz = GeneratedQuizResponse.model_validate(
            {
                "quiz_id": uuid4(),
                "material_id": uuid4(),
                "topic": "Biology",
                "questions": [
                    {
                        "question": "Where is DNA stored?",
                        "options": ["Nucleus", "Ribosome", "Cell wall", "Cytoplasm"],
                        "correct_option_index": 0,
                        "explanation": "The source identifies the nucleus.",
                        "source_excerpt": "DNA is stored in the nucleus.",
                        "difficulty": "medium",
                    }
                ],
            }
        )
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", return_value=instructor),
            patch("app.routers.quiz.generate_quiz_from_document", new=AsyncMock(return_value=quiz)) as generate,
        ):
            response = await self.client.post(
                "/api/v1/quizzes/generate",
                headers={"Authorization": "Bearer test-token", "Idempotency-Key": "request-key-123"},
                data={"course_id": str(uuid4()), "num_questions": "1", "difficulty": "medium", "model": "custom/model"},
                files={"file": ("lesson.txt", b"DNA source text", "text/plain")},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["topic"], "Biology")
        self.assertNotIn("correct_option_id", response.json()["questions"][0])
        self.assertEqual(generate.await_args.kwargs["request_key"], "request-key-123")

    async def test_ai_generation_persists_source_to_owned_course(self):
        instructor = Principal(uuid4(), Role.instructor, "Instructor")
        course_id = uuid4()
        self.session.get.return_value = Course(id=course_id, owner_id=instructor.id, title="Course")
        material = Material(course_id=course_id, original_filename="lesson.txt", storage_key="lesson.txt")
        chunk = MaterialChunk(material_id=material.id, ordinal=0, text="Mitochondria produce ATP.")
        self.session.exec.return_value.all.return_value = [chunk]
        quiz = QuizResponse.model_validate(
            {
                "topic": "Biology",
                "questions": [
                    {
                        "question": "What produces ATP?",
                        "options": ["Mitochondria", "Ribosome", "Nucleus", "Cell wall"],
                        "correct_option_index": 0,
                        "explanation": "The source states that mitochondria produce ATP.",
                        "source_excerpt": "Mitochondria produce ATP.",
                        "difficulty": "medium",
                    }
                ],
            }
        )
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", return_value=instructor),
            patch("app.controllers.quiz_generation.settings.openrouter_api_key", "test-key"),
            patch("app.controllers.quiz_generation.persist_course_material", return_value=(material, [])) as persist,
            patch("app.controllers.quiz_generation.generate_quiz", new=AsyncMock(return_value=quiz)),
        ):
            response = await self.client.post(
                "/api/v1/quizzes/generate",
                headers={"Authorization": "Bearer test-token"},
                data={"course_id": str(course_id), "num_questions": "1"},
                files={"file": ("lesson.txt", b"Biology source", "text/plain")},
            )
            self.session.get.side_effect = [self.session.get.return_value, material]
            regenerated = await self.client.post(
                "/api/v1/quizzes/generate",
                headers={"Authorization": "Bearer test-token"},
                data={"course_id": str(course_id), "material_id": str(material.id), "num_questions": "1"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(regenerated.status_code, 200)
        self.assertNotEqual(response.json()["quiz_id"], regenerated.json()["quiz_id"])
        self.assertEqual(regenerated.json()["material_id"], response.json()["material_id"])
        persist.assert_called_once()
        self.assertEqual(persist.call_args.kwargs["course_id"], course_id)
        self.assertEqual(persist.call_args.kwargs["content"], b"Biology source")
        self.assertEqual(persist.call_args.kwargs["token"], "test-token")
        saved_quiz = next(call.args[0] for call in self.session.add.call_args_list if isinstance(call.args[0], Quiz))
        saved_question = self.session.add_all.call_args_list[0].args[0][0]
        self.assertEqual(response.json()["quiz_id"], str(saved_quiz.id))
        self.assertEqual(response.json()["material_id"], str(material.id))
        self.assertEqual(saved_question.quiz_id, saved_quiz.id)
        self.assertEqual(saved_question.source_chunk_id, chunk.id)
        self.assertFalse(saved_question.approved)
        self.assertTrue(any(isinstance(call.args[0], QuizGeneration) for call in self.session.add.call_args_list))
        self.session.delete.assert_not_called()

    async def test_generated_evidence_must_match_material_before_quiz_is_saved(self):
        from app.controllers.quiz_generation import generate_quiz_from_document
        from app.services.quiz_generator import QuizGenerationError

        instructor = Principal(uuid4(), Role.instructor, "Instructor")
        course_id = uuid4()
        material = Material(course_id=course_id, original_filename="lesson.txt", storage_key="lesson.txt")
        chunk = MaterialChunk(material_id=material.id, ordinal=0, text="Trees store data hierarchically.")
        self.session.get.side_effect = [Course(id=course_id, owner_id=instructor.id, title="Trees"), material]
        self.session.exec.return_value.all.return_value = [chunk]
        bad_output = QuizResponse.model_validate({
            "topic": "Trees",
            "questions": [{
                "question": "What do trees store?",
                "options": ["Data", "Water", "Heat", "Air"],
                "correct_option_index": 0,
                "explanation": "Unsupported excerpt test.",
                "source_excerpt": "This sentence is not in the material.",
                "difficulty": "easy",
            }],
        })
        with (
            patch("app.controllers.quiz_generation.settings.openrouter_api_key", "test-key"),
            patch("app.controllers.quiz_generation.generate_quiz", new=AsyncMock(return_value=bad_output)),
        ):
            with self.assertRaises(HTTPException) as invalid_evidence:
                await generate_quiz_from_document(
                    course_id, "", b"", "token", instructor, self.session, 1, "easy", None, material.id
                )
        self.assertEqual(invalid_evidence.exception.status_code, 502)
        self.assertFalse(any(isinstance(call.args[0], Quiz) for call in self.session.add.call_args_list))

    async def test_openrouter_failure_maps_to_502_without_touching_existing_quiz(self):
        from app.controllers.quiz_generation import generate_quiz_from_document
        from app.services.quiz_generator import QuizGenerationError

        instructor = Principal(uuid4(), Role.instructor, "Instructor")
        course_id = uuid4()
        material = Material(course_id=course_id, original_filename="lesson.txt", storage_key="lesson.txt")
        old_quiz = Quiz(course_id=course_id, title="Existing", duration_seconds=300)
        chunk = MaterialChunk(material_id=material.id, ordinal=0, text="Trees store data hierarchically.")
        self.session.get.side_effect = [Course(id=course_id, owner_id=instructor.id, title="Trees"), material]
        self.session.exec.return_value.all.return_value = [chunk]
        with (
            patch("app.controllers.quiz_generation.settings.openrouter_api_key", "test-key"),
            patch("app.controllers.quiz_generation.generate_quiz", new=AsyncMock(side_effect=QuizGenerationError("upstream failed"))),
        ):
            with self.assertRaises(HTTPException) as provider_failure:
                await generate_quiz_from_document(
                    course_id, "", b"", "token", instructor, self.session, 1, "easy", None, material.id
                )
        self.assertEqual(provider_failure.exception.status_code, 502)
        self.assertEqual(old_quiz.title, "Existing")
        self.assertFalse(any(isinstance(call.args[0], Quiz) for call in self.session.add.call_args_list))
        self.session.delete.assert_not_called()

    async def test_generation_retry_reuses_stored_provider_response_and_quiz(self):
        from app.controllers.quiz_generation import generate_quiz_from_document
        from app.services.quiz_generator import QuizCompletion

        instructor = Principal(uuid4(), Role.instructor, "Instructor")
        course_id = uuid4()
        course = Course(id=course_id, owner_id=instructor.id, title="Trees")
        material = Material(course_id=course_id, original_filename="lesson.txt", storage_key="lesson.txt")
        chunk = MaterialChunk(material_id=material.id, ordinal=0, text="Mitochondria produce ATP.")
        quiz_data = {
            "topic": "Biology",
            "questions": [{
                "question": "What produces ATP?",
                "options": ["Mitochondria", "Ribosome", "Nucleus", "Cell wall"],
                "correct_option_index": 0,
                "explanation": "The source says mitochondria produce ATP.",
                "source_excerpt": "Mitochondria produce ATP.",
                "difficulty": "easy",
            }],
        }
        parsed_quiz = QuizResponse.model_validate(quiz_data)
        raw_content = parsed_quiz.model_dump_json()
        generation_rows = []

        def capture_add(value):
            if isinstance(value, QuizGeneration):
                generation_rows.append(value)

        def query_result(*, rows=None, first=None):
            result = Mock()
            result.all.return_value = rows or []
            result.first.return_value = first
            return result

        self.session.get.side_effect = [course, material, course, material, course, material]
        self.session.exec.side_effect = [
            query_result(rows=[chunk]), query_result(first=None),
            query_result(rows=[chunk]), query_result(first=generation_rows[0] if generation_rows else None),
        ]
        self.session.add.side_effect = capture_add

        async def fake_generate(*args, on_response=None, **kwargs):
            on_response(QuizCompletion(
                model="nvidia/nemotron-3.5-super-vl:free",
                content=raw_content,
                finish_reason="stop",
                prompt_tokens=100,
                completion_tokens=200,
            ))
            return parsed_quiz

        with patch("app.controllers.quiz_generation.settings.openrouter_api_key", "test-key"), patch(
            "app.controllers.quiz_generation.generate_quiz", new=AsyncMock(side_effect=fake_generate)
        ) as provider:
            first = await generate_quiz_from_document(
                course_id, "", b"", "token", instructor, self.session, 1, "easy", None,
                material.id, "retry-key-123",
            )
            self.session.exec.side_effect = [
                query_result(rows=[chunk]), query_result(first=generation_rows[0]),
            ]
            second = await generate_quiz_from_document(
                course_id, "", b"", "token", instructor, self.session, 1, "easy", None,
                material.id, "retry-key-123",
            )
            self.session.exec.side_effect = [
                query_result(rows=[chunk]), query_result(first=generation_rows[0]),
            ]
            with self.assertRaises(HTTPException) as conflict:
                await generate_quiz_from_document(
                    course_id, "", b"", "token", instructor, self.session, 2, "easy", None,
                    material.id, "retry-key-123",
                )

        self.assertEqual(first.quiz_id, second.quiz_id)
        self.assertEqual(first.model_dump_json(), second.model_dump_json())
        self.assertEqual(provider.await_count, 1)
        self.assertEqual(generation_rows[0].raw_content, raw_content)
        self.assertEqual(generation_rows[0].status, "complete")
        self.assertEqual(generation_rows[0].prompt_tokens, 100)
        self.assertEqual(conflict.exception.status_code, 409)

    async def test_quiz_delete_owner_removes_dependent_answers_attempts_questions_and_quiz(self):
        instructor = Principal(uuid4(), Role.instructor, "Instructor")
        course = Course(owner_id=instructor.id, title="Course")
        quiz = Quiz(course_id=course.id, title="Quiz", duration_seconds=300)
        self.session.get.side_effect = [quiz, course]
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", return_value=instructor),
        ):
            response = await self.client.delete(
                f"/api/quizzes/{quiz.id}", headers={"Authorization": "Bearer test-token"}
            )

        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.session.exec.call_count, 4)
        statements = [str(call.args[0]).lower() for call in self.session.exec.call_args_list]
        self.assertIn("delete from answer", statements[0])
        self.assertIn("delete from attempt", statements[1])
        self.assertIn("delete from question", statements[2])
        self.assertIn("delete from quizgeneration", statements[3])
        self.session.delete.assert_called_once_with(quiz)
        self.session.commit.assert_called_once()

    async def test_quiz_delete_denies_non_owner_and_student_without_deletes(self):
        owner = Principal(uuid4(), Role.instructor, "Owner")
        other_instructor = Principal(uuid4(), Role.instructor, "Other")
        course = Course(owner_id=owner.id, title="Course")
        quiz = Quiz(course_id=course.id, title="Quiz", duration_seconds=300)
        self.session.get.side_effect = [quiz, course]
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", side_effect=[other_instructor, Principal(uuid4(), Role.student, "Student")]),
        ):
            non_owner = await self.client.delete(
                f"/api/quizzes/{quiz.id}", headers={"Authorization": "Bearer test-token"}
            )
            student = await self.client.delete(
                f"/api/quizzes/{quiz.id}", headers={"Authorization": "Bearer test-token"}
            )

        self.assertEqual(non_owner.status_code, 404)
        self.assertEqual(student.status_code, 403)
        self.session.exec.assert_not_called()
        self.session.delete.assert_not_called()
        self.session.commit.assert_not_called()

    async def test_quiz_delete_unknown_id_returns_404_without_deletes(self):
        instructor = Principal(uuid4(), Role.instructor, "Instructor")
        self.session.get.return_value = None
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", return_value=instructor),
        ):
            response = await self.client.delete(
                f"/api/quizzes/{uuid4()}", headers={"Authorization": "Bearer test-token"}
            )

        self.assertEqual(response.status_code, 404)
        self.session.exec.assert_not_called()
        self.session.delete.assert_not_called()
        self.session.commit.assert_not_called()

    async def test_ai_generation_rejects_unsupported_files_and_missing_key(self):
        instructor = Principal(uuid4(), Role.instructor, "Instructor")
        course_id = uuid4()
        self.session.get.return_value = Course(id=course_id, owner_id=instructor.id, title="Course")
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", return_value=instructor),
        ):
            unsupported = await self.client.post(
                "/api/v1/quizzes/generate",
                headers={"Authorization": "Bearer test-token"},
                data={"course_id": str(course_id)},
                files={"file": ("lesson.md", b"source", "text/markdown")},
            )
            with patch("app.controllers.quiz_generation.settings.openrouter_api_key", None):
                missing_key = await self.client.post(
                    "/api/v1/quizzes/generate",
                    headers={"Authorization": "Bearer test-token"},
                    data={"course_id": str(course_id)},
                    files={"file": ("lesson.txt", b"valid source text", "text/plain")},
                )

        self.assertEqual(unsupported.status_code, 400)
        self.assertEqual(missing_key.status_code, 503)

    async def test_instructor_cannot_generate_for_another_instructors_course(self):
        instructor = Principal(uuid4(), Role.instructor, "Instructor")
        self.session.get.return_value = Course(id=uuid4(), owner_id=uuid4(), title="Other course")
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", return_value=instructor),
        ):
            response = await self.client.post(
                "/api/v1/quizzes/generate",
                headers={"Authorization": "Bearer test-token"},
                data={"course_id": str(uuid4())},
                files={"file": ("lesson.txt", b"source text", "text/plain")},
            )

        self.assertEqual(response.status_code, 404)

    async def test_cors_preflight_does_not_require_authentication(self):
        response = await self.client.options(
            "/api/courses/00000000-0000-0000-0000-000000000000/materials",
            headers={
                "Origin": settings.frontend_origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["access-control-allow-origin"], settings.frontend_origin)

    async def test_course_and_material_routes_are_published_in_openapi(self):
        paths = app.openapi()["paths"]

        self.assertIn("/api/courses/{course_id}", paths)
        self.assertIn("/api/courses/{course_id}/materials", paths)
        self.assertIn("/api/materials/{material_id}/download", paths)
        self.assertIn("/api/courses/{course_id}/quizzes", paths)
        self.assertIn("/api/quizzes/{quiz_id}/student-questions", paths)
        self.assertIn("/api/quizzes/{quiz_id}/attempts", paths)
        self.assertIn("/api/attempts/{attempt_id}/submit", paths)
        self.assertIn("/api/student/progress", paths)
        self.assertIn("multipart/form-data", paths["/api/courses/{course_id}/materials"]["post"]["requestBody"]["content"])


if __name__ == "__main__":
    unittest.main()
