"""Calls the attendance service and turns its errors into HTTP responses."""
from sqlalchemy.orm import Session

from api.attendance import attendance_service
from api.attendance.attendance_schemas import AttendanceChange, AttendanceCreate, SubjectSummary
from core import http_errors
from db.models import User


def record_attendance(db: Session, user: User, data: AttendanceCreate) -> AttendanceChange:
    return http_errors.run(lambda: attendance_service.record_attendance(db, user, data))


def summarize(db: Session, user: User) -> list[SubjectSummary]:
    return attendance_service.summarize(db, user)
