"""Request and response models for subjects (US-005, US-006)."""
from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

# Surrounding spaces are removed first, so "   " counts as empty and is rejected.
SubjectName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class SubjectCreate(BaseModel):
    name: SubjectName
    is_weak_subject: bool = False
    exam_date: date | None = None


class SubjectUpdate(BaseModel):
    """Only the fields sent are changed. Send "exam_date": null to clear the exam date."""

    name: SubjectName | None = None
    is_weak_subject: bool | None = None
    exam_date: date | None = None

    @model_validator(mode="after")
    def _required_fields_are_not_null(self) -> "SubjectUpdate":
        for field in ("name", "is_weak_subject"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} can't be null")
        return self


class SubjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    is_weak_subject: bool
    exam_date: date | None


class SubjectDeletePreview(BaseModel):
    """What deleting the subject would also remove, for the confirmation dialog (US-005)."""

    assignments: int
    notes: int
    study_sessions: int
    attendance_records: int
