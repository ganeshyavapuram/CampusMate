"""Request and response models for assignments (US-024)."""
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints, model_validator

from api.gamification.gamification_schemas import CompletionReward
from core.schema_types import UtcDateTime

AssignmentStatus = Literal["pending", "completed"]

# Surrounding spaces are removed first, so "   " counts as empty and is rejected.
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class AssignmentCreate(BaseModel):
    title: Title
    subject_id: str
    due_date: date
    description: Description | None = None


class AssignmentUpdate(BaseModel):
    """Only the fields sent are changed. Send "description": null to clear the description."""

    title: Title | None = None
    subject_id: str | None = None
    due_date: date | None = None
    description: Description | None = None

    @model_validator(mode="after")
    def _required_fields_are_not_null(self) -> "AssignmentUpdate":
        for field in ("title", "subject_id", "due_date"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} can't be null")
        return self


class AssignmentOut(BaseModel):
    id: str
    subject_id: str
    subject_name: str
    title: str
    description: str | None
    due_date: date
    status: AssignmentStatus
    is_due_soon: bool  # pending and due today or tomorrow (US-027)
    is_overdue: bool  # pending and due before today (US-028)
    completed_at: UtcDateTime | None


class AssignmentCompleted(AssignmentOut):
    reward: CompletionReward
