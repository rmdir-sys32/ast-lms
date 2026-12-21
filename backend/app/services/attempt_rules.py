import secrets
from collections.abc import Sequence
from uuid import UUID

from fastapi import HTTPException

from app.models import Attempt, Question
from app.views.quiz import AnswerInput


def shuffled_order(questions: Sequence[Question]) -> tuple[list[str], dict[str, list[str]]]:
    rng = secrets.SystemRandom()
    ordered_questions = list(questions)
    rng.shuffle(ordered_questions)
    question_order = [str(question.id) for question in ordered_questions]
    option_order: dict[str, list[str]] = {}
    for question in ordered_questions:
        option_ids = [str(option["id"]) for option in question.options]
        rng.shuffle(option_ids)
        option_order[str(question.id)] = option_ids
    return question_order, option_order


def score_submission(
    attempt: Attempt,
    questions: Sequence[Question],
    answers: Sequence[AnswerInput],
) -> tuple[int, list[tuple[UUID, str | None]]]:
    question_map = {question.id: question for question in questions}
    try:
        order = [UUID(question_id) for question_id in attempt.question_order]
    except (TypeError, ValueError) as exc:
        raise HTTPException(409, "Saved attempt order is invalid.") from exc
    if set(order) != set(question_map) or len(order) != len(set(order)):
        raise HTTPException(409, "Saved attempt questions no longer match the published quiz.")
    for question_id in order:
        saved_option_ids = attempt.option_order.get(str(question_id), [])
        actual_option_ids = [str(option["id"]) for option in question_map[question_id].options]
        if len(saved_option_ids) != len(set(saved_option_ids)) or set(saved_option_ids) != set(actual_option_ids):
            raise HTTPException(409, "Saved attempt options no longer match the published quiz.")

    submitted: dict[UUID, str | None] = {}
    for answer in answers:
        if answer.question_id in submitted:
            raise HTTPException(422, "Each question can be answered only once.")
        if answer.question_id not in question_map:
            raise HTTPException(422, "Answer contains a question outside this attempt.")
        option_ids = attempt.option_order.get(str(answer.question_id), [])
        if answer.selected_option_id is not None and answer.selected_option_id not in option_ids:
            raise HTTPException(422, "Selected option is not part of this question's saved order.")
        submitted[answer.question_id] = answer.selected_option_id

    rows = [(question_id, submitted.get(question_id)) for question_id in order]
    score = sum(
        selected_option_id == question_map[question_id].correct_option_id
        for question_id, selected_option_id in rows
    )
    return score, rows
