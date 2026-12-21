from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models import AttemptState, PublishState


class QuizCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    duration_seconds: int = Field(gt=0, le=14400)


class QuizUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    duration_seconds: int | None = Field(default=None, gt=0, le=14400)


class QuizView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    course_id: UUID
    title: str
    duration_seconds: int
    status: PublishState
    created_at: datetime


class QuestionOption(BaseModel):
    id: str = Field(min_length=1, max_length=40, pattern=r"^[a-zA-Z0-9_-]+$")
    text: str = Field(min_length=1, max_length=500)


class QuestionDraft(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)
    options: list[QuestionOption] = Field(min_length=4, max_length=4)
    correct_option_id: str = Field(min_length=1, max_length=40)
    source_chunk_id: UUID
    source_excerpt: str = Field(min_length=1, max_length=2000)

    @model_validator(mode="after")
    def validate_options(self):
        ids = [option.id for option in self.options]
        texts = [" ".join(option.text.split()).casefold() for option in self.options]
        if len(set(ids)) != 4 or len(set(texts)) != 4:
            raise ValueError("A question must have four distinct option IDs and texts.")
        if self.correct_option_id not in ids:
            raise ValueError("correct_option_id must match one of the option IDs.")
        if not self.prompt.strip() or not self.source_excerpt.strip():
            raise ValueError("Prompt and source excerpt cannot be blank.")
        return self


class QuestionUpdate(BaseModel):
    prompt: str | None = Field(default=None, min_length=1, max_length=2000)
    options: list[QuestionOption] | None = Field(default=None, min_length=4, max_length=4)
    correct_option_id: str | None = Field(default=None, min_length=1, max_length=40)
    source_chunk_id: UUID | None = None
    source_excerpt: str | None = Field(default=None, min_length=1, max_length=2000)


class QuestionApproval(BaseModel):
    approved: bool


class QuestionEditorView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    quiz_id: UUID
    prompt: str
    options: list[QuestionOption]
    correct_option_id: str
    source_chunk_id: UUID
    source_excerpt: str
    approved: bool
    created_at: datetime


class StudentQuestionView(BaseModel):
    id: UUID
    prompt: str
    options: list[QuestionOption]


class AnswerInput(BaseModel):
    question_id: UUID
    selected_option_id: str | None = Field(default=None, min_length=1, max_length=40)


class AttemptSubmit(BaseModel):
    answers: list[AnswerInput] = Field(default_factory=list, max_length=100)


class AttemptQuestionView(StudentQuestionView):
    pass


class AttemptSessionView(BaseModel):
    id: UUID
    status: AttemptState
    started_at: datetime
    expires_at: datetime
    score: int | None
    total_questions: int | None
    questions: list[AttemptQuestionView]


class AttemptResultView(BaseModel):
    id: UUID
    status: AttemptState
    score: int
    total_questions: int


class CourseProgressView(BaseModel):
    course_id: UUID
    course_title: str
    published_quizzes: int
    submitted_quizzes: int
