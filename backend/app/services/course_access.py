from sqlmodel import Session, select

from app.auth import Principal
from app.models import Course, Enrollment, Role


def can_read_course(course: Course, user: Principal, session: Session) -> bool:
    if course.owner_id == user.id:
        return True
    if user.role != Role.student or course.status.value != "published":
        return False
    return session.exec(
        select(Enrollment.id).where(
            Enrollment.course_id == course.id,
            Enrollment.student_id == user.id,
            Enrollment.left_at.is_(None),
        )
    ).first() is not None
