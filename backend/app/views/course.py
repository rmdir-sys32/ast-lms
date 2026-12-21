from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models import ExtractionState, PublishState


class CourseCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=2000)


class CourseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)


class CourseView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    owner_id: UUID
    title: str
    description: str
    status: PublishState
    created_at: datetime


class InstructorCourseView(CourseView):
    passkey: str


class EnrollmentRequest(BaseModel):
    passkey: str = Field(min_length=14, max_length=14, pattern=r"^AST-[A-Z0-9]{10}$")


class CourseMemberView(BaseModel):
    student_id: UUID
    display_name: str
    enrolled_at: datetime


class CourseMembersView(BaseModel):
    count: int
    members: list[CourseMemberView]


class MaterialView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    course_id: UUID
    original_filename: str
    extraction_status: ExtractionState
    extraction_error: str | None
    created_at: datetime


class MaterialUpdate(BaseModel):
    original_filename: str = Field(min_length=1, max_length=255)
