"""Attendance URLs."""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from api.attendance import attendance_controller
from api.attendance.attendance_schemas import (
    AttendanceChange,
    AttendanceCreate,
    AttendanceOut,
    AttendanceUpdate,
    SubjectSummary,
)
from api.auth.auth_dependency import get_current_user
from db.database import get_db
from db.models import Attendance, User

attendance_router = APIRouter(prefix="/attendance", tags=["attendance"])


@attendance_router.post("", response_model=AttendanceChange, status_code=status.HTTP_201_CREATED)
def record_attendance(
    data: AttendanceCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> AttendanceChange:
    """Logs one class. 422 for a future date; 409 if that subject and date are already logged."""
    return attendance_controller.record_attendance(db, user, data)


@attendance_router.get("/summary", response_model=list[SubjectSummary])
def summarize(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[SubjectSummary]:
    """Each subject's percentage, classes needed or that can be missed, and warning."""
    return attendance_controller.summarize(db, user)


@attendance_router.get("", response_model=list[AttendanceOut])
def list_records(
    subject_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[Attendance]:
    """One subject's records, newest first."""
    return attendance_controller.list_records(db, user, subject_id)


@attendance_router.patch("/{record_id}", response_model=AttendanceChange)
def update_record(
    record_id: str, data: AttendanceUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> AttendanceChange:
    """Switches a record between present and absent."""
    return attendance_controller.update_record(db, user, record_id, data)


@attendance_router.delete("/{record_id}", response_model=SubjectSummary)
def delete_record(
    record_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> SubjectSummary:
    """Deletes the record and returns the subject's recalculated summary."""
    return attendance_controller.delete_record(db, user, record_id)
