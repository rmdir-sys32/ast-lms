from datetime import datetime, timezone
from enum import StrEnum
import secrets
from uuid import UUID, uuid4

from sqlalchemy import Column, Computed, DateTime, Enum as SAEnum, ForeignKey, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_course_passkey() -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "AST-" + "".join(secrets.choice(alphabet) for _ in range(10))


class Role(StrEnum):
    instructor = "instructor"
    student = "student"


class PublishState(StrEnum):
    draft = "draft"
    published = "published"


class ExtractionState(StrEnum):
    pending = "pending"
    ready = "ready"
    failed = "failed"


class AttemptState(StrEnum):
    in_progress = "in_progress"
    submitted = "submitted"
    expired = "expired"


def postgres_enum(enum_type: type[StrEnum], name: str) -> SAEnum:
    """Bind SQLModel values to the PostgreSQL enums already used by Supabase."""
    return SAEnum(
        enum_type,
        name=name,
        values_callable=lambda members: [member.value for member in members],
    )


class UserProfile(SQLModel, table=True):
    __tablename__ = "user_profiles"

    # Supabase owns auth.users outside SQLModel metadata; the SQL migration keeps the DB FK.
    id: UUID = Field(sa_column=Column(PGUUID(as_uuid=True), primary_key=True))
    role: Role = Field(sa_type=postgres_enum(Role, "role"))
    display_name: str
    created_at: datetime = Field(default_factory=utc_now)


class Course(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    owner_id: UUID = Field(foreign_key="user_profiles.id", index=True)
    title: str
    description: str = ""
    passkey: str = Field(default_factory=new_course_passkey, max_length=14)
    passkey_hash: str = Field(sa_column=Column(
        Text, Computed("encode(sha256(passkey::bytea), 'hex')", persisted=True),
        nullable=False,
    ))
    __table_args__ = (UniqueConstraint("passkey", name="course_passkey_unique"),)
    status: PublishState = Field(
        default=PublishState.draft,
        sa_type=postgres_enum(PublishState, "publishstate"),
    )
    created_at: datetime = Field(default_factory=utc_now)


class Material(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    course_id: UUID = Field(foreign_key="course.id", index=True)
    original_filename: str
    storage_key: str = Field(unique=True, index=True)
    extraction_status: ExtractionState = Field(
        default=ExtractionState.pending,
        sa_type=postgres_enum(ExtractionState, "extractionstate"),
    )
    extraction_error: str | None = None
    created_at: datetime = Field(default_factory=utc_now)


class MaterialChunk(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    material_id: UUID = Field(foreign_key="material.id", index=True)
    ordinal: int
    text: str
    location: str = ""
    __table_args__ = (UniqueConstraint("material_id", "ordinal"),)


class Enrollment(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    student_id: UUID = Field(foreign_key="user_profiles.id", index=True)
    course_id: UUID = Field(foreign_key="course.id", index=True)
    created_at: datetime = Field(default_factory=utc_now)
    left_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))
    __table_args__ = (UniqueConstraint("student_id", "course_id"),)


class Quiz(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    course_id: UUID = Field(foreign_key="course.id", index=True)
    title: str
    duration_seconds: int = Field(gt=0)
    status: PublishState = Field(
        default=PublishState.draft,
        sa_type=postgres_enum(PublishState, "publishstate"),
    )
    created_at: datetime = Field(default_factory=utc_now)


class QuizGeneration(SQLModel, table=True):
    """Persisted provider output and retry response for quiz generation."""

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(index=True)
    course_id: UUID = Field(index=True)
    material_id: UUID | None = Field(default=None, index=True)
    quiz_id: UUID | None = Field(default=None, index=True)
    request_key: str | None = Field(default=None, max_length=128)
    request_fingerprint: str = Field(max_length=64, index=True)
    provider_model: str
    status: str = "pending"
    raw_content: str | None = Field(default=None, sa_type=Text)
    finish_reason: str | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    response_payload: str | None = Field(default=None, sa_type=Text)
    error_detail: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    __table_args__ = (UniqueConstraint("user_id", "request_key"),)


class Question(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    quiz_id: UUID = Field(foreign_key="quiz.id", index=True)
    prompt: str
    options: list[dict[str, str]] = Field(sa_column=Column(JSONB, nullable=False))
    correct_option_id: str
    source_chunk_id: UUID = Field(foreign_key="materialchunk.id")
    source_excerpt: str
    approved: bool = False
    created_at: datetime = Field(default_factory=utc_now)


class Attempt(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    student_id: UUID = Field(foreign_key="user_profiles.id", index=True)
    quiz_id: UUID = Field(foreign_key="quiz.id", index=True)
    started_at: datetime = Field(default_factory=utc_now)
    expires_at: datetime
    question_order: list[str] = Field(sa_column=Column(JSONB, nullable=False))
    option_order: dict[str, list[str]] = Field(sa_column=Column(JSONB, nullable=False))
    status: AttemptState = Field(
        default=AttemptState.in_progress,
        sa_type=postgres_enum(AttemptState, "attemptstate"),
    )
    score: int | None = None
    total_questions: int | None = None
    __table_args__ = (UniqueConstraint("student_id", "quiz_id"),)


class Answer(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    attempt_id: UUID = Field(foreign_key="attempt.id", index=True)
    question_id: UUID = Field(foreign_key="question.id")
    selected_option_id: str | None = None
    __table_args__ = (UniqueConstraint("attempt_id", "question_id"),)
