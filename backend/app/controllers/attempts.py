from datetime import timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.auth import Principal, require_role
from app.database import get_session
from app.models import (
    Answer,
    Attempt,
    AttemptState,
    Course,
    Enrollment,
    Question,
    Quiz,
    PublishState,
    Role,
    utc_now,
)
from app.services.attempt_rules import score_submission, shuffled_order
from app.services.course_access import can_read_course
from app.views.quiz import (
    AttemptResultView,
    AttemptSessionView,
    AttemptSubmit,
    CourseProgressView,
    QuestionOption,
)


router = APIRouter(tags=["attempts"])


def attempt_questions(attempt: Attempt, questions: list[Question]):
    if attempt.status == AttemptState.expired:
        return []
    by_id = {str(question.id): question for question in questions}
    result = []
    for question_id in attempt.question_order:
        question = by_id.get(question_id)
        if question is None:
            continue
        options_by_id = {str(option["id"]): option for option in question.options}
        options = [
            QuestionOption.model_validate(options_by_id[option_id])
            for option_id in attempt.option_order.get(question_id, [])
            if option_id in options_by_id
        ]
        result.append({"id": question.id, "prompt": question.prompt, "options": options})
    return result


def attempt_view(attempt: Attempt, session: Session) -> AttemptSessionView:
    questions = session.exec(select(Question).where(Question.quiz_id == attempt.quiz_id)).all()
    return AttemptSessionView(
        id=attempt.id,
        status=attempt.status,
        started_at=attempt.started_at,
        expires_at=attempt.expires_at,
        score=attempt.score,
        total_questions=attempt.total_questions,
        questions=attempt_questions(attempt, questions),
    )


def owned_attempt(attempt_id: UUID, user: Principal, session: Session, lock: bool = False) -> Attempt:
    statement = select(Attempt).join(Quiz, Quiz.id == Attempt.quiz_id).join(
        Enrollment, Enrollment.course_id == Quiz.course_id
    ).where(
        Attempt.id == attempt_id, Attempt.student_id == user.id,
        Enrollment.student_id == user.id, Enrollment.left_at.is_(None),
    )
    if lock:
        statement = statement.with_for_update(of=(Attempt, Enrollment))
    attempt = session.exec(statement).first()
    if attempt is None:
        raise HTTPException(404, "attempt not found")
    return attempt


@router.post("/api/quizzes/{quiz_id}/attempts", response_model=AttemptSessionView)
def start_attempt(
    quiz_id: UUID,
    user: Principal = Depends(require_role(Role.student)),
    session: Session = Depends(get_session),
):
    quiz = session.get(Quiz, quiz_id)
    course = session.get(Course, quiz.course_id) if quiz else None
    if (
        not quiz
        or not course
        or course.status != PublishState.published
        or quiz.status != PublishState.published
    ):
        raise HTTPException(404, "published quiz not found")
    enrolled = session.exec(
        select(Enrollment.id).where(
            Enrollment.student_id == user.id,
            Enrollment.course_id == quiz.course_id,
            Enrollment.left_at.is_(None),
        )
    ).first()
    if not enrolled:
        raise HTTPException(404, "published quiz not found")

    attempt = session.exec(
        select(Attempt).where(Attempt.student_id == user.id, Attempt.quiz_id == quiz_id)
    ).first()
    now = utc_now()
    if attempt:
        if attempt.status == AttemptState.in_progress and now >= attempt.expires_at:
            attempt.status = AttemptState.expired
            session.add(attempt)
            session.commit()
            session.refresh(attempt)
        return attempt_view(attempt, session)

    questions = session.exec(
        select(Question).where(Question.quiz_id == quiz_id, Question.approved.is_(True))
    ).all()
    if not questions:
        raise HTTPException(409, "Published quiz has no approved questions.")
    question_order, option_order = shuffled_order(questions)
    attempt = Attempt(
        student_id=user.id,
        quiz_id=quiz_id,
        started_at=now,
        expires_at=now + timedelta(seconds=quiz.duration_seconds),
        question_order=question_order,
        option_order=option_order,
        status=AttemptState.in_progress,
    )
    session.add(attempt)
    try:
        session.commit()
        session.refresh(attempt)
    except IntegrityError:
        session.rollback()
        attempt = session.exec(
            select(Attempt).where(Attempt.student_id == user.id, Attempt.quiz_id == quiz_id)
        ).first()
        if attempt is None:
            raise
    return attempt_view(attempt, session)


@router.get("/api/attempts/{attempt_id}", response_model=AttemptSessionView)
def get_attempt(
    attempt_id: UUID,
    user: Principal = Depends(require_role(Role.student)),
    session: Session = Depends(get_session),
):
    attempt = owned_attempt(attempt_id, user, session, lock=True)
    if attempt.status == AttemptState.in_progress and utc_now() >= attempt.expires_at:
        attempt.status = AttemptState.expired
        session.add(attempt)
        session.commit()
        session.refresh(attempt)
    return attempt_view(attempt, session)


@router.post("/api/attempts/{attempt_id}/submit", response_model=AttemptResultView)
def submit_attempt(
    attempt_id: UUID,
    payload: AttemptSubmit,
    user: Principal = Depends(require_role(Role.student)),
    session: Session = Depends(get_session),
):
    attempt = owned_attempt(attempt_id, user, session, lock=True)
    if attempt.status == AttemptState.submitted:
        return AttemptResultView(
            id=attempt.id,
            status=attempt.status,
            score=attempt.score or 0,
            total_questions=attempt.total_questions or 0,
        )
    if attempt.status == AttemptState.expired:
        raise HTTPException(409, "This attempt has expired.")
    if utc_now() >= attempt.expires_at:
        attempt.status = AttemptState.expired
        session.add(attempt)
        session.commit()
        raise HTTPException(409, "This attempt has expired.")

    questions = session.exec(select(Question).where(Question.quiz_id == attempt.quiz_id)).all()
    score, answers = score_submission(attempt, questions, payload.answers)
    for question_id, selected_option_id in answers:
        session.add(
            Answer(
                attempt_id=attempt.id,
                question_id=question_id,
                selected_option_id=selected_option_id,
            )
        )
    attempt.status = AttemptState.submitted
    attempt.score = score
    attempt.total_questions = len(attempt.question_order)
    session.add(attempt)
    session.commit()
    session.refresh(attempt)
    return AttemptResultView(
        id=attempt.id,
        status=attempt.status,
        score=attempt.score or 0,
        total_questions=attempt.total_questions or 0,
    )


@router.get("/api/student/progress", response_model=list[CourseProgressView])
def student_progress(
    user: Principal = Depends(require_role(Role.student)),
    session: Session = Depends(get_session),
):
    enrollments = session.exec(select(Enrollment).where(
        Enrollment.student_id == user.id, Enrollment.left_at.is_(None)
    )).all()
    progress = []
    for enrollment in enrollments:
        course = session.get(Course, enrollment.course_id)
        if not course or course.status != PublishState.published:
            continue
        quizzes = session.exec(
            select(Quiz.id).where(
                Quiz.course_id == course.id,
                Quiz.status == PublishState.published,
            )
        ).all()
        submitted = 0
        if quizzes:
            submitted = len(
                session.exec(
                    select(Attempt.id).where(
                        Attempt.student_id == user.id,
                        Attempt.quiz_id.in_(quizzes),
                        Attempt.status == AttemptState.submitted,
                    )
                ).all()
            )
        progress.append(
            CourseProgressView(
                course_id=course.id,
                course_title=course.title,
                published_quizzes=len(quizzes),
                submitted_quizzes=submitted,
            )
        )
    return progress
