"""Request and response models for assignments (US-024)."""
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

AssignmentStatus = Literal["pending", "completed"]

# Surrounding spaces are removed first, so "   " counts as empty and is rejected.
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class AssignmentCreate(BaseModel):
    title: Title
    subject_id: str
    due_date: date
    description: Description | None = None


class AssignmentOut(BaseModel):
    id: str
    subject_id: str
    subject_name: str
    title: str
    description: str | None
    due_date: date
    status: AssignmentStatus
    completed_at: datetime | None
