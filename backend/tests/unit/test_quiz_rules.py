import unittest
from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException

from app.models import Attempt, Course, MaterialChunk, PublishState, Question, utc_now
from app.services.attempt_rules import score_submission, shuffled_order
from app.services.quiz_rules import validate_quiz_publish, validate_source_excerpt
from app.views.quiz import AnswerInput, QuestionDraft, StudentQuestionView


class QuizRuleTests(unittest.TestCase):
    def test_evidence_excerpt_matches_case_and_whitespace_normalized_source(self):
        chunk = MaterialChunk(material_id=uuid4(), ordinal=0, text="Course   source text across lines.")

        validate_source_excerpt(chunk, "SOURCE text across\nlines.")

    def test_evidence_excerpt_must_be_in_source_chunk(self):
        chunk = MaterialChunk(material_id=uuid4(), ordinal=0, text="Known source text.")

        with self.assertRaises(HTTPException) as raised:
            validate_source_excerpt(chunk, "Unsupported claim.")

        self.assertEqual(raised.exception.status_code, 422)

    def test_question_requires_four_distinct_options_and_valid_answer_id(self):
        payload = {
            "prompt": "Which fact is supported?",
            "options": [
                {"id": "a", "text": "One"},
                {"id": "b", "text": "Two"},
                {"id": "c", "text": "Three"},
                {"id": "d", "text": "Four"},
            ],
            "correct_option_id": "c",
            "source_chunk_id": str(uuid4()),
            "source_excerpt": "Source excerpt.",
        }

        self.assertEqual(QuestionDraft.model_validate(payload).correct_option_id, "c")
        payload["correct_option_id"] = "missing"
        with self.assertRaises(ValueError):
            QuestionDraft.model_validate(payload)

    def test_quiz_needs_published_course_and_all_questions_approved(self):
        course = Course(owner_id=uuid4(), title="Course", status=PublishState.draft)
        question = Question(
            quiz_id=uuid4(),
            prompt="Question?",
            options=[{"id": "a", "text": "Answer"}],
            correct_option_id="a",
            source_chunk_id=uuid4(),
            source_excerpt="Source.",
        )
        with self.assertRaises(HTTPException):
            validate_quiz_publish(course, [question])
        course.status = PublishState.published
        with self.assertRaises(HTTPException):
            validate_quiz_publish(course, [])
        with self.assertRaises(HTTPException):
            validate_quiz_publish(course, [question])
        question.approved = True
        validate_quiz_publish(course, [question])

    def test_student_question_view_has_no_answer_key_or_source_evidence(self):
        self.assertEqual(set(StudentQuestionView.model_fields), {"id", "prompt", "options"})

    def test_attempt_order_persists_question_and_option_sets(self):
        questions = [
            Question(
                quiz_id=uuid4(),
                prompt="Question?",
                options=[{"id": option_id, "text": option_id} for option_id in ("a", "b", "c", "d")],
                correct_option_id="a",
                source_chunk_id=uuid4(),
                source_excerpt="Source.",
            )
            for _ in range(3)
        ]

        question_order, option_order = shuffled_order(questions)

        self.assertEqual(set(question_order), {str(question.id) for question in questions})
        self.assertEqual(set(option_order), set(question_order))
        self.assertTrue(all(set(ids) == {"a", "b", "c", "d"} for ids in option_order.values()))

    def test_attempt_randomization_uses_and_persists_question_and_option_permutations(self):
        questions = [
            Question(
                quiz_id=uuid4(),
                prompt=f"Question {number}",
                options=[{"id": key, "text": key} for key in ("a", "b", "c", "d")],
                correct_option_id="a",
                source_chunk_id=uuid4(),
                source_excerpt="Source.",
            )
            for number in range(3)
        ]

        class ReverseRandom:
            @staticmethod
            def shuffle(items):
                items.reverse()

        with patch("app.services.attempt_rules.secrets.SystemRandom", return_value=ReverseRandom()):
            question_order, option_order = shuffled_order(questions)

        self.assertEqual(question_order, [str(question.id) for question in reversed(questions)])
        self.assertTrue(all(ids == ["d", "c", "b", "a"] for ids in option_order.values()))

    def test_submission_scores_known_answers_and_counts_omissions_wrong(self):
        questions = [
            Question(
                quiz_id=uuid4(),
                prompt="Question?",
                options=[{"id": option_id, "text": option_id} for option_id in ("a", "b", "c", "d")],
                correct_option_id=correct,
                source_chunk_id=uuid4(),
                source_excerpt="Source.",
            )
            for correct in ("a", "b")
        ]
        order = [str(question.id) for question in questions]
        attempt = Attempt(
            student_id=uuid4(),
            quiz_id=uuid4(),
            expires_at=utc_now() + timedelta(minutes=10),
            question_order=order,
            option_order={question_id: ["a", "b", "c", "d"] for question_id in order},
        )

        score, answers = score_submission(
            attempt,
            questions,
            [AnswerInput(question_id=questions[0].id, selected_option_id="a")],
        )

        self.assertEqual(score, 1)
        self.assertEqual(answers, [(questions[0].id, "a"), (questions[1].id, None)])

    def test_submission_rejects_option_from_outside_saved_order(self):
        question = Question(
            quiz_id=uuid4(),
            prompt="Question?",
            options=[{"id": "a", "text": "A"}],
            correct_option_id="a",
            source_chunk_id=uuid4(),
            source_excerpt="Source.",
        )
        attempt = Attempt(
            student_id=uuid4(),
            quiz_id=question.quiz_id,
            expires_at=utc_now() + timedelta(minutes=10),
            question_order=[str(question.id)],
            option_order={str(question.id): ["a"]},
        )

        with self.assertRaises(HTTPException):
            score_submission(
                attempt,
                [question],
                [AnswerInput(question_id=question.id, selected_option_id="z")],
            )

    def test_submission_rejects_duplicate_and_out_of_attempt_questions(self):
        question = Question(
            quiz_id=uuid4(),
            prompt="Question?",
            options=[{"id": key, "text": key} for key in ("a", "b", "c", "d")],
            correct_option_id="a",
            source_chunk_id=uuid4(),
            source_excerpt="Source.",
        )
        attempt = Attempt(
            student_id=uuid4(),
            quiz_id=question.quiz_id,
            expires_at=utc_now() + timedelta(minutes=10),
            question_order=[str(question.id)],
            option_order={str(question.id): ["a", "b", "c", "d"]},
        )
        answer = AnswerInput(question_id=question.id, selected_option_id="a")

        with self.assertRaises(HTTPException) as duplicate:
            score_submission(attempt, [question], [answer, answer])
        self.assertEqual(duplicate.exception.status_code, 422)

        with self.assertRaises(HTTPException) as outside:
            score_submission(
                attempt,
                [question],
                [AnswerInput(question_id=uuid4(), selected_option_id="a")],
            )
        self.assertEqual(outside.exception.status_code, 422)


if __name__ == "__main__":
    unittest.main()
