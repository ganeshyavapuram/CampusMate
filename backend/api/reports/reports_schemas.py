"""Response models for the four reports (US-039 to US-042)."""
from datetime import date

from pydantic import BaseModel

from core.schema_types import UtcDateTime


class WeeklySubject(BaseModel):
    subject_name: str
    minutes_completed: int
    sessions_completed: int
    sessions_planned: int  # every session of the week, whatever became of it


class WeeklyReport(BaseModel):
    week_start: date  # a Monday
    week_end: date
    subjects: list[WeeklySubject]
    assignments_due: int
    assignments_completed: int
    assignments_completed_percent: float | None  # None when nothing was due


class AttendanceRow(BaseModel):
    subject_name: str
    held: int
    attended: int
    percentage: float | None
    status: str


class AssignmentsRow(BaseModel):
    subject_name: str
    pending: int  # overdue ones included
    completed: int
    overdue: int


class NotesRow(BaseModel):
    subject_name: str
    title: str
    uploaded_at: UtcDateTime
    summary_start: str | None  # the first 200 characters
    best_score: int | None
    best_total: int | None
