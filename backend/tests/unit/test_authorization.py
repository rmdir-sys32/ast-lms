import unittest
from uuid import uuid4
from unittest.mock import Mock

from fastapi import HTTPException

from app.auth import Principal, require_role
from app.models import Course, PublishState, Role
from app.services.course_access import can_read_course


class RoleAuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.instructor = Principal(uuid4(), Role.instructor, "Instructor")
        self.student = Principal(uuid4(), Role.student, "Student")

    def test_matching_role_is_returned(self):
        self.assertIs(require_role(Role.instructor)(self.instructor), self.instructor)

    def test_wrong_role_is_forbidden(self):
        with self.assertRaises(HTTPException) as raised:
            require_role(Role.instructor)(self.student)

        self.assertEqual(raised.exception.status_code, 403)

    def test_course_owner_can_read_materials(self):
        course = Course(owner_id=self.instructor.id, title="Course", status=PublishState.draft)

        self.assertTrue(can_read_course(course, self.instructor, Mock()))

    def test_enrolled_student_can_read_published_course_materials(self):
        course = Course(owner_id=self.instructor.id, title="Course", status=PublishState.published)
        session = Mock()
        session.exec.return_value.first.return_value = object()

        self.assertTrue(can_read_course(course, self.student, session))

    def test_unenrolled_student_and_student_on_draft_are_denied(self):
        published = Course(owner_id=self.instructor.id, title="Published", status=PublishState.published)
        draft = Course(owner_id=self.instructor.id, title="Draft", status=PublishState.draft)
        session = Mock()
        session.exec.return_value.first.return_value = None

        self.assertFalse(can_read_course(published, self.student, session))
        self.assertFalse(can_read_course(draft, self.student, session))


if __name__ == "__main__":
    unittest.main()
