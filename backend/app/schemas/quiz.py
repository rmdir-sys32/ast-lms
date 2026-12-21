from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class QuizQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    question: str = Field(min_length=1, max_length=2000)
    options: list[str] = Field(min_length=4, max_length=4)
    correct_option_index: int = Field(ge=0, le=3)
    explanation: str = Field(min_length=1, max_length=4000)
    source_excerpt: str = Field(min_length=1, max_length=2000)
    difficulty: Literal["easy", "medium", "hard"]

    @field_validator("question", "explanation", "source_excerpt")
    @classmethod
    def require_nonblank_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Text cannot be blank.")
        return value


    @model_validator(mode="after")
    def validate_options(self):
        self.options = [option.strip() for option in self.options]
        if any(not option for option in self.options):
            raise ValueError("Options cannot be blank.")
        normalized = [" ".join(option.split()).casefold() for option in self.options]
        if len(set(normalized)) != 4:
            raise ValueError("Options must be distinct.")
        return self


class QuizResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    topic: str = Field(min_length=1, max_length=200)
    questions: list[QuizQuestion] = Field(min_length=1, max_length=20)

    @field_validator("topic")
    @classmethod
    def require_nonblank_topic(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Topic cannot be blank.")
        return value


class GeneratedQuizResponse(QuizResponse):
    quiz_id: UUID
    material_id: UUID
