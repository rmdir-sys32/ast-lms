from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.auth import Principal, require_role, current_user
from app.database import get_session
from app.models import Course, Enrollment, Role, PublishState

router = APIRouter(prefix="/api/courses", tags=["courses"])


@router.get("/instructor")
def instructor_courses(
    user: Principal = Depends(require_role(Role.instructor)),
    session: Session = Depends(get_session),
):
    return session.exec(select(Course).where(Course.owner_id == user.id)).all()


@router.get("")
def catalog(user: Principal = Depends(current_user), session: Session = Depends(get_session)):
    return session.exec(select(Course).where(Course.status == PublishState.published)).all()


@router.post("", status_code=201)
def create_course(payload: dict, user: Principal = Depends(require_role(Role.instructor)), session: Session = Depends(get_session)):
    title = str(payload.get("title", "")).strip()
    if not title:
        raise HTTPException(422, "title is required")
    course = Course(owner_id=user.id, title=title, description=str(payload.get("description", "")))
    session.add(course)
    session.commit()
    session.refresh(course)
    return course


@router.patch("/{course_id}/publish")
def publish_course(course_id: UUID, user: Principal = Depends(require_role(Role.instructor)), session: Session = Depends(get_session)):
    course = session.get(Course, course_id)
    if not course or course.owner_id != user.id:
        raise HTTPException(404, "course not found")
    course.status = PublishState.published
    session.add(course)
    session.commit()
    session.refresh(course)
    return course


@router.post("/{course_id}/enroll", status_code=201)
def enroll(course_id: UUID, user: Principal = Depends(require_role(Role.student)), session: Session = Depends(get_session)):
    course = session.get(Course, course_id)
    if not course or course.status != PublishState.published:
        raise HTTPException(404, "published course not found")
    row = session.exec(select(Enrollment).where(Enrollment.course_id == course_id, Enrollment.student_id == user.id)).first()
    if row:
        return row
    row = Enrollment(course_id=course_id, student_id=user.id)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row
