from uuid import UUID
import hmac
from hashlib import sha256

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.auth import Principal, require_role, current_user
from app.database import get_session
from app.models import Answer, Attempt, Course, Enrollment, Material, MaterialChunk, Question, Quiz, QuizGeneration, Role, PublishState, UserProfile, utc_now
from app.controllers.materials import bearer_token
from app.services.material_list_cache import invalidate_material_list
from app.services.supabase_storage import delete_objects
from app.views.course import CourseCreate, CourseMemberView, CourseMembersView, CourseUpdate, CourseView, EnrollmentRequest, InstructorCourseView

router = APIRouter(prefix="/api/courses", tags=["courses"])


@router.get("/instructor", response_model=list[InstructorCourseView])
def instructor_courses(
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    return session.exec(select(Course).where(Course.owner_id == user.id)).all()


@router.get("", response_model=list[CourseView])
def catalog(user: Principal = Depends(current_user), session: Session = Depends(get_session)):
    return session.exec(select(Course).where(Course.status == PublishState.published)).all()


@router.post("", status_code=201, response_model=InstructorCourseView)
def create_course(
    payload: CourseCreate,
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    title = payload.title.strip()
    if not title:
        raise HTTPException(422, "title is required")
    for _ in range(5):
        course = Course(owner_id=user.id, title=title, description=payload.description.strip())
        session.add(course)
        try:
            session.commit()
            break
        except IntegrityError as exc:
            session.rollback()
            if getattr(getattr(exc.orig, "diag", None), "constraint_name", None) != "course_passkey_unique":
                raise
    else:
        raise HTTPException(503, "Could not allocate a unique course passkey. Try again.")
    session.refresh(course)
    return course


@router.patch("/{course_id}", response_model=InstructorCourseView)
def update_course(
    course_id: UUID,
    payload: CourseUpdate,
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    course = session.get(Course, course_id)
    if not course or course.owner_id != user.id:
        raise HTTPException(404, "course not found")
    if not payload.model_fields_set:
        raise HTTPException(422, "provide a title or description to update")
    if "title" in payload.model_fields_set:
        if payload.title is None:
            raise HTTPException(422, "title cannot be empty")
        title = payload.title.strip()
        if not title:
            raise HTTPException(422, "title cannot be empty")
        course.title = title
    if "description" in payload.model_fields_set:
        course.description = (payload.description or "").strip()
    session.add(course)
    session.commit()
    session.refresh(course)
    return course


@router.patch("/{course_id}/publish", response_model=InstructorCourseView)
def publish_course(course_id: UUID, user: Principal = Depends(require_role(Role.instructor)), session: Session = Depends(get_session)):
    course = session.get(Course, course_id)
    if not course or course.owner_id != user.id:
        raise HTTPException(404, "course not found")
    course.status = PublishState.published
    session.add(course)
    session.commit()
    session.refresh(course)
    return course


@router.get("/{course_id}/members", response_model=CourseMembersView)
def course_members(
    course_id: UUID,
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
) -> CourseMembersView:
    course = session.get(Course, course_id)
    if course is None or course.owner_id != user.id:
        raise HTTPException(404, "course not found")
    rows = session.exec(
        select(Enrollment.student_id, UserProfile.display_name, Enrollment.created_at)
        .join(UserProfile, UserProfile.id == Enrollment.student_id)
        .where(Enrollment.course_id == course_id, Enrollment.left_at.is_(None))
        .order_by(UserProfile.display_name, Enrollment.student_id)
    ).all()
    members = [
        CourseMemberView(student_id=student_id, display_name=name, enrolled_at=created_at)
        for student_id, name, created_at in rows
    ]
    return CourseMembersView(count=len(members), members=members)


@router.post("/{course_id}/enroll", status_code=201)
def enroll(
    course_id: UUID,
    payload: EnrollmentRequest,
    user: Principal = Depends(require_role(Role.student)),
    session: Session = Depends(get_session),
):
    course = session.get(Course, course_id)
    if not course or course.status != PublishState.published:
        raise HTTPException(404, "published course not found")
    submitted_hash = sha256(payload.passkey.encode("ascii")).hexdigest()
    if not hmac.compare_digest(submitted_hash, course.passkey_hash):
        raise HTTPException(403, "Invalid course passkey")
    row = session.exec(select(Enrollment).where(
        Enrollment.course_id == course_id, Enrollment.student_id == user.id
    ).with_for_update()).first()
    if row:
        if row.left_at is not None:
            row.left_at = None
            session.commit()
            session.refresh(row)
        return row
    row = Enrollment(course_id=course_id, student_id=user.id)
    session.add(row)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        existing = session.exec(select(Enrollment).where(
            Enrollment.course_id == course_id, Enrollment.student_id == user.id
        ).with_for_update()).first()
        if existing is None:
            raise
        if existing.left_at is not None:
            existing.left_at = None
            session.commit()
        return existing
    session.refresh(row)
    return row


@router.delete("/{course_id}/enrollment", status_code=204)
def leave_course(
    course_id: UUID,
    user: Principal = Depends(require_role(Role.student)),
    session: Session = Depends(get_session),
):
    enrollment = session.exec(select(Enrollment).where(
        Enrollment.course_id == course_id, Enrollment.student_id == user.id
    ).with_for_update()).first()
    if enrollment is None:
        raise HTTPException(404, "enrollment not found")
    if enrollment.left_at is None:
        enrollment.left_at = utc_now()
        session.commit()


@router.delete("/{course_id}", status_code=204)
def delete_course(
    course_id: UUID,
    request: Request,
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    course = session.exec(select(Course).where(
        Course.id == course_id, Course.owner_id == user.id
    ).with_for_update()).first()
    if course is None:
        raise HTTPException(404, "course not found")
    materials = select(Material.id).where(Material.course_id == course_id)
    quizzes = select(Quiz.id).where(Quiz.course_id == course_id)
    attempts = select(Attempt.id).where(Attempt.quiz_id.in_(quizzes))
    questions = select(Question.id).where(Question.quiz_id.in_(quizzes))
    keys = list(session.exec(select(Material.storage_key).where(Material.course_id == course_id)))
    session.exec(delete(Answer).where(Answer.attempt_id.in_(attempts) | Answer.question_id.in_(questions)))
    session.exec(delete(QuizGeneration).where(QuizGeneration.course_id == course_id))
    session.exec(delete(Attempt).where(Attempt.quiz_id.in_(quizzes)))
    session.exec(delete(Question).where(Question.quiz_id.in_(quizzes)))
    session.exec(delete(Quiz).where(Quiz.course_id == course_id))
    session.exec(delete(MaterialChunk).where(MaterialChunk.material_id.in_(materials)))
    session.exec(delete(Material).where(Material.course_id == course_id))
    session.exec(delete(Enrollment).where(Enrollment.course_id == course_id))
    session.delete(course)
    session.flush()
    if keys:
        delete_objects(keys, bearer_token(request))
    session.commit()
    invalidate_material_list(course_id)
