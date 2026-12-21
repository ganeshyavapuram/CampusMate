"""Request and response models for subjects (US-005, US-006)."""
from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

# Surrounding spaces are removed first, so "   " counts as empty and is rejected.
SubjectName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class SubjectCreate(BaseModel):
    name: SubjectName
    is_weak_subject: bool = False
    exam_date: date | None = None


class SubjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    is_weak_subject: bool
    exam_date: date | None
