import unittest
from unittest.mock import Mock
from uuid import uuid4

from fastapi import HTTPException

from app.auth import Principal
from app.controllers.quizzes import delete_quiz, publish_quiz, set_question_approval, update_quiz
from app.models import Course, Material, MaterialChunk, PublishState, Question, Quiz, Role
from app.views.quiz import QuestionApproval, QuizUpdate


class QuizControllerGuardTests(unittest.TestCase):
    def setUp(self):
        self.owner = Principal(uuid4(), Role.instructor, "Instructor")
        self.course = Course(owner_id=self.owner.id, title="Course", status=PublishState.published)
        self.quiz = Quiz(course_id=self.course.id, title="Quiz", duration_seconds=300)
        self.session = Mock()

    def test_published_quiz_cannot_be_edited(self):
        self.quiz.status = PublishState.published
        self.session.get.side_effect = [self.quiz, self.course]

        with self.assertRaises(HTTPException) as blocked:
            update_quiz(self.quiz.id, QuizUpdate(title="Changed"), self.owner, self.session)

        self.assertEqual(blocked.exception.status_code, 409)
        self.session.commit.assert_not_called()

    def test_quiz_publish_requires_every_question_approved(self):
        question = Question(
            quiz_id=self.quiz.id,
            prompt="Question?",
            options=[{"id": key, "text": key} for key in ("a", "b", "c", "d")],
            correct_option_id="a",
            source_chunk_id=uuid4(),
            source_excerpt="Evidence.",
        )
        self.session.get.side_effect = [self.quiz, self.course, self.course]
        self.session.exec.return_value.all.return_value = [question]

        with self.assertRaises(HTTPException) as blocked:
            publish_quiz(self.quiz.id, self.owner, self.session)

        self.assertEqual(blocked.exception.status_code, 409)
        self.session.commit.assert_not_called()

    def test_question_cannot_be_approved_without_matching_source_evidence(self):
        source_id = uuid4()
        question = Question(
            quiz_id=self.quiz.id,
            prompt="Question?",
            options=[{"id": key, "text": key} for key in ("a", "b", "c", "d")],
            correct_option_id="a",
            source_chunk_id=source_id,
            source_excerpt="This is fabricated.",
        )
        chunk = MaterialChunk(material_id=uuid4(), ordinal=0, text="This text is authentic.")
        material = Material(course_id=self.course.id, original_filename="source.txt", storage_key="source")
        self.session.get.side_effect = [question, self.quiz, self.course, chunk, material]

        with self.assertRaises(HTTPException) as blocked:
            set_question_approval(question.id, QuestionApproval(approved=True), self.owner, self.session)

        self.assertEqual(blocked.exception.status_code, 422)
        self.session.commit.assert_not_called()

    def test_owner_can_delete_saved_quiz_and_its_dependents(self):
        self.session.get.side_effect = [self.quiz, self.course]

        result = delete_quiz(self.quiz.id, self.owner, self.session)

        self.assertIsNone(result)
        self.assertEqual(self.session.exec.call_count, 4)
        self.session.delete.assert_called_once_with(self.quiz)
        self.session.commit.assert_called_once()

    def test_non_owner_cannot_delete_saved_quiz(self):
        other_instructor = Principal(uuid4(), Role.instructor, "Other instructor")
        self.session.get.side_effect = [self.quiz, self.course]

        with self.assertRaises(HTTPException) as blocked:
            delete_quiz(self.quiz.id, other_instructor, self.session)

        self.assertEqual(blocked.exception.status_code, 404)
        self.session.exec.assert_not_called()
        self.session.delete.assert_not_called()
        self.session.commit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
