from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, delete, select

from app.auth import Principal, current_user, require_role
from app.database import get_session
from app.models import Answer, Attempt, Course, Enrollment, Material, MaterialChunk, Question, Quiz, QuizGeneration, Role, PublishState
from app.services.course_access import can_read_course
from app.services.quiz_rules import validate_quiz_publish, validate_source_excerpt
from app.views.quiz import (
    QuestionApproval,
    QuestionDraft,
    QuestionEditorView,
    QuestionOption,
    QuestionUpdate,
    QuizCreate,
    QuizUpdate,
    QuizView,
    StudentQuestionView,
)


router = APIRouter(tags=["quizzes"])


def owned_quiz(quiz_id: UUID, user: Principal, session: Session, *, lock: bool = False) -> Quiz:
    quiz = session.get(Quiz, quiz_id, with_for_update=lock)
    course = session.get(Course, quiz.course_id) if quiz else None
    if not quiz or not course or course.owner_id != user.id:
        raise HTTPException(404, "quiz not found")
    return quiz


def question_source(quiz: Quiz, chunk_id: UUID, session: Session) -> MaterialChunk:
    chunk = session.get(MaterialChunk, chunk_id)
    material = session.get(Material, chunk.material_id) if chunk else None
    if not chunk or not material or material.course_id != quiz.course_id:
        raise HTTPException(422, "Source chunk must belong to a material in this course.")
    return chunk


@router.get("/api/courses/{course_id}/quizzes", response_model=list[QuizView])
def list_quizzes(
    course_id: UUID,
    user: Principal = Depends(current_user),
    session: Session = Depends(get_session),
):
    course = session.get(Course, course_id)
    if not course:
        raise HTTPException(404, "course not found")
    if user.role == Role.instructor:
        if course.owner_id != user.id:
            raise HTTPException(404, "course not found")
        statement = select(Quiz).where(Quiz.course_id == course_id)
    else:
        if course.status != PublishState.published or not can_read_course(course, user, session):
            raise HTTPException(404, "course not found")
        statement = select(Quiz).where(
            Quiz.course_id == course_id,
            Quiz.status == PublishState.published,
        )
    return session.exec(statement.order_by(Quiz.created_at)).all()


@router.post("/api/courses/{course_id}/quizzes", status_code=201, response_model=QuizView)
def create_quiz(
    course_id: UUID,
    payload: QuizCreate,
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    course = session.get(Course, course_id)
    if not course or course.owner_id != user.id:
        raise HTTPException(404, "course not found")
    title = payload.title.strip()
    if not title:
        raise HTTPException(422, "title is required")
    quiz = Quiz(course_id=course_id, title=title, duration_seconds=payload.duration_seconds)
    session.add(quiz)
    session.commit()
    session.refresh(quiz)
    return quiz


@router.patch("/api/quizzes/{quiz_id}", response_model=QuizView)
def update_quiz(
    quiz_id: UUID,
    payload: QuizUpdate,
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    quiz = owned_quiz(quiz_id, user, session, lock=True)
    if quiz.status == PublishState.published:
        raise HTTPException(409, "Published quizzes are locked.")
    if not payload.model_fields_set:
        raise HTTPException(422, "provide a title or duration to update")
    if "title" in payload.model_fields_set:
        if payload.title is None or not payload.title.strip():
            raise HTTPException(422, "title is required")
        quiz.title = payload.title.strip()
    if "duration_seconds" in payload.model_fields_set:
        if payload.duration_seconds is None:
            raise HTTPException(422, "duration_seconds is required")
        quiz.duration_seconds = payload.duration_seconds
    session.add(quiz)
    session.commit()
    session.refresh(quiz)
    return quiz


@router.delete("/api/quizzes/{quiz_id}", status_code=204)
def delete_quiz(
    quiz_id: UUID,
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    quiz = owned_quiz(quiz_id, user, session, lock=True)
    attempts = select(Attempt.id).where(Attempt.quiz_id == quiz_id)
    questions = select(Question.id).where(Question.quiz_id == quiz_id)
    session.exec(delete(Answer).where(
        Answer.attempt_id.in_(attempts) | Answer.question_id.in_(questions)
    ))
    session.exec(delete(Attempt).where(Attempt.quiz_id == quiz_id))
    session.exec(delete(Question).where(Question.quiz_id == quiz_id))
    session.exec(delete(QuizGeneration).where(QuizGeneration.quiz_id == quiz_id))
    session.delete(quiz)
    session.commit()


@router.patch("/api/quizzes/{quiz_id}/publish", response_model=QuizView)
def publish_quiz(
    quiz_id: UUID,
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    quiz = owned_quiz(quiz_id, user, session, lock=True)
    if quiz.status == PublishState.published:
        return quiz
    course = session.get(Course, quiz.course_id)
    questions = session.exec(select(Question).where(Question.quiz_id == quiz_id)).all()
    if not course:
        raise HTTPException(404, "course not found")
    validate_quiz_publish(course, questions)
    quiz.status = PublishState.published
    session.add(quiz)
    session.commit()
    session.refresh(quiz)
    return quiz


@router.get("/api/quizzes/{quiz_id}/questions", response_model=list[QuestionEditorView])
def list_editor_questions(
    quiz_id: UUID,
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    quiz = owned_quiz(quiz_id, user, session)
    return session.exec(select(Question).where(Question.quiz_id == quiz.id).order_by(Question.created_at)).all()


@router.post(
    "/api/quizzes/{quiz_id}/questions",
    status_code=201,
    response_model=QuestionEditorView,
)
def create_question(
    quiz_id: UUID,
    payload: QuestionDraft,
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    quiz = owned_quiz(quiz_id, user, session, lock=True)
    if quiz.status == PublishState.published:
        raise HTTPException(409, "Published quizzes are locked.")
    chunk = question_source(quiz, payload.source_chunk_id, session)
    validate_source_excerpt(chunk, payload.source_excerpt)
    question = Question(
        quiz_id=quiz_id,
        prompt=payload.prompt.strip(),
        options=[option.model_dump() for option in payload.options],
        correct_option_id=payload.correct_option_id,
        source_chunk_id=payload.source_chunk_id,
        source_excerpt=payload.source_excerpt.strip(),
    )
    if not question.prompt:
        raise HTTPException(422, "prompt is required")
    session.add(question)
    session.commit()
    session.refresh(question)
    return question


@router.patch("/api/questions/{question_id}", response_model=QuestionEditorView)
def update_question(
    question_id: UUID,
    payload: QuestionUpdate,
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    question = session.get(Question, question_id)
    if not question:
        raise HTTPException(404, "question not found")
    quiz = owned_quiz(question.quiz_id, user, session, lock=True)
    if quiz.status == PublishState.published:
        raise HTTPException(409, "Published quizzes are locked.")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(422, "provide question content to update")
    values = {
        "prompt": question.prompt,
        "options": question.options,
        "correct_option_id": question.correct_option_id,
        "source_chunk_id": question.source_chunk_id,
        "source_excerpt": question.source_excerpt,
    }
    values.update({key: value for key, value in changes.items() if value is not None})
    draft = QuestionDraft.model_validate(values)
    chunk = question_source(quiz, draft.source_chunk_id, session)
    validate_source_excerpt(chunk, draft.source_excerpt)
    question.prompt = draft.prompt.strip()
    if not question.prompt:
        raise HTTPException(422, "prompt is required")
    question.options = [option.model_dump() for option in draft.options]
    question.correct_option_id = draft.correct_option_id
    question.source_chunk_id = draft.source_chunk_id
    question.source_excerpt = draft.source_excerpt.strip()
    question.approved = False
    session.add(question)
    session.commit()
    session.refresh(question)
    return question


@router.patch("/api/questions/{question_id}/approval", response_model=QuestionEditorView)
def set_question_approval(
    question_id: UUID,
    payload: QuestionApproval,
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    question = session.get(Question, question_id)
    if not question:
        raise HTTPException(404, "question not found")
    quiz = owned_quiz(question.quiz_id, user, session, lock=True)
    if quiz.status == PublishState.published:
        raise HTTPException(409, "Published quizzes are locked.")
    if payload.approved:
        chunk = question_source(quiz, question.source_chunk_id, session)
        validate_source_excerpt(chunk, question.source_excerpt)
    question.approved = payload.approved
    session.add(question)
    session.commit()
    session.refresh(question)
    return question


@router.delete("/api/questions/{question_id}", status_code=204)
def delete_question(
    question_id: UUID,
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    question = session.get(Question, question_id)
    if not question:
        raise HTTPException(404, "question not found")
    quiz = owned_quiz(question.quiz_id, user, session, lock=True)
    if quiz.status == PublishState.published:
        raise HTTPException(409, "Published quizzes are locked.")
    session.delete(question)
    session.commit()


@router.get(
    "/api/quizzes/{quiz_id}/student-questions",
    response_model=list[StudentQuestionView],
)
def list_student_questions(
    quiz_id: UUID,
    user: Principal = Depends(require_role(Role.student)),
    session: Session = Depends(get_session),
):
    quiz = session.get(Quiz, quiz_id)
    course = session.get(Course, quiz.course_id) if quiz else None
    if (
        not quiz
        or not course
        or quiz.status != PublishState.published
        or course.status != PublishState.published
        or not can_read_course(course, user, session)
    ):
        raise HTTPException(404, "published quiz not found")
    questions = session.exec(select(Question).where(Question.quiz_id == quiz_id).order_by(Question.created_at)).all()
    return [
        StudentQuestionView(
            id=question.id,
            prompt=question.prompt,
            options=[QuestionOption.model_validate(option) for option in question.options],
        )
        for question in questions
    ]
