"""Report URLs. Add ?format=csv to any of them to download a CSV file."""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.auth.auth_dependency import get_current_user
from api.reports import reports_controller
from api.reports.reports_controller import Format
from api.reports.reports_schemas import AssignmentsRow, AttendanceRow, NotesRow, WeeklyReport
from db.database import get_db
from db.models import User

reports_router = APIRouter(prefix="/reports", tags=["reports"])


@reports_router.get("/weekly", response_model=WeeklyReport)
def weekly(
    week_start: date | None = None,
    format: Format = "json",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Study time and assignments for one Monday-to-Sunday week, by default the current one."""
    return reports_controller.weekly(db, user, week_start, format)


@reports_router.get("/attendance", response_model=list[AttendanceRow])
def attendance(format: Format = "json", user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Classes held and attended, percentage and status per subject."""
    return reports_controller.attendance(db, user, format)


@reports_router.get("/assignments", response_model=list[AssignmentsRow])
def assignments(
    subject_id: str | None = None,
    format: Format = "json",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Pending, completed and overdue assignments per subject."""
    return reports_controller.assignments(db, user, subject_id, format)


@reports_router.get("/notes", response_model=list[NotesRow])
def notes(
    subject_id: str | None = None,
    format: Format = "json",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Every note with the start of its summary and its best quiz score."""
    return reports_controller.notes(db, user, subject_id, format)
