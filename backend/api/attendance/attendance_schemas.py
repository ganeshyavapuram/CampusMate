"""Request and response models for attendance (US-030, US-032, US-033)."""
import datetime as dt

from pydantic import BaseModel, ConfigDict

from api.attendance.attendance_calculations import AttendanceStatus


class AttendanceCreate(BaseModel):
    subject_id: str
    date: dt.date
    present: bool


class AttendanceUpdate(BaseModel):
    present: bool


class AttendanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    subject_id: str
    date: dt.date
    present: bool


class SubjectSummary(BaseModel):
    """One subject's attendance, worked out only from logged records, never from the timetable (US-007)."""

    subject_id: str
    subject_name: str
    attended: int
    total: int
    percentage: float | None
    classes_needed: int
    classes_can_miss: int
    status: AttendanceStatus
    needs_warning: bool
    threshold: int
    next_class_date: dt.date | None


class AttendanceChange(BaseModel):
    """The saved record with its subject's recalculated summary."""

    record: AttendanceOut
    summary: SubjectSummary
