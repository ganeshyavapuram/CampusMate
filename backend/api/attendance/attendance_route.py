"""Attendance URLs."""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from api.attendance import attendance_controller
from api.attendance.attendance_schemas import AttendanceChange, AttendanceCreate, SubjectSummary
from api.auth.auth_dependency import get_current_user
from db.database import get_db
from db.models import User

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
