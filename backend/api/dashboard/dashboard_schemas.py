"""Response model for the dashboard: one request fills the whole screen (US-008)."""
from datetime import date

from pydantic import BaseModel

from api.assignments.assignments_schemas import AssignmentOut
from api.attendance.attendance_schemas import SubjectSummary
from api.subjects.timetable_schemas import SlotOut


class SessionBrief(BaseModel):
    id: str
    subject_id: str
    subject_name: str
    scheduled_date: date
    duration_minutes: int


class UpcomingExam(BaseModel):
    subject_id: str
    subject_name: str
    exam_date: date
    days_left: int


class RewardsBrief(BaseModel):
    xp_total: int
    level: int
    xp_in_level: int
    xp_per_level: int
    current_streak: int


class DashboardOut(BaseModel):
    name: str
    today: date
    todays_classes: list[SlotOut]
    todays_sessions: list[SessionBrief]
    pending_assignments: list[AssignmentOut]
    upcoming_exams: list[UpcomingExam]
    attendance: list[SubjectSummary]
    rewards: RewardsBrief


class SuggestionOut(BaseModel):
    text: str | None  # None when the student has no subjects yet
