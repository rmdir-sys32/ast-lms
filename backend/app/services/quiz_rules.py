import re

from fastapi import HTTPException

from app.models import Course, MaterialChunk, Question, PublishState


def normalize_evidence(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().strip(".…").strip().casefold()


def validate_source_excerpt(chunk: MaterialChunk, excerpt: str) -> None:
    if normalize_evidence(excerpt) not in normalize_evidence(chunk.text):
        raise HTTPException(422, "Source excerpt must match the selected material chunk.")


def validate_quiz_publish(course: Course, questions: list[Question]) -> None:
    if course.status != PublishState.published:
        raise HTTPException(409, "Publish the course before publishing its quiz.")
    if not questions:
        raise HTTPException(409, "Add at least one question before publishing.")
    if len(questions) > 100:
        raise HTTPException(409, "A quiz can contain at most 100 questions.")
    if any(not question.approved for question in questions):
        raise HTTPException(409, "Approve every question before publishing.")
