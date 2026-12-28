"""Request and response models for notes (US-017 to US-023)."""
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator

from core.schema_types import UtcDateTime


class NoteOut(BaseModel):
    """A row in the notes list."""

    id: str
    subject_id: str
    subject_name: str
    title: str
    uploaded_at: UtcDateTime


class NoteDetail(NoteOut):
    summary: str | None
    is_shortened: bool  # the AI only reads the first part of a long note


QUIZ_LENGTH = 8
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class QuizQuestion(BaseModel):
    """One question as the AI must send it. One index means exactly one right answer (US-018)."""

    question: Text
    options: Annotated[list[Text], Field(min_length=4, max_length=4)]
    correct_index: Annotated[int, Field(ge=0, le=3, strict=True)]

    @field_validator("options")
    @classmethod
    def _options_are_different(cls, options: list[str]) -> list[str]:
        if len({option.lower() for option in options}) != len(options):
            raise ValueError("two options are the same")
        return options


Quiz = Annotated[list[QuizQuestion], Field(min_length=QUIZ_LENGTH, max_length=QUIZ_LENGTH)]


class QuestionOut(BaseModel):
    """A question without its answer, which is only sent after the quiz is submitted (US-019)."""

    question: str
    options: list[str]


class AttemptCreate(BaseModel):
    """The chosen option (0 to 3) for each question in order; null for an unanswered one."""

    answers: list[Annotated[int, Field(ge=0, le=3)] | None]


class AttemptOut(BaseModel):
    id: str
    score: int
    total: int
    taken_at: UtcDateTime


class AttemptResult(AttemptOut):
    correct_answers: list[int]
    new_badges: list[str]


class AttemptHistory(BaseModel):
    attempts: list[AttemptOut]  # newest first
    best: AttemptOut | None


class NoteUpdate(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
