"""Calls the attendance service and turns its errors into HTTP responses."""
from sqlalchemy.orm import Session

from api.attendance import attendance_service
from api.attendance.attendance_schemas import AttendanceChange, AttendanceCreate, AttendanceUpdate, SubjectSummary
from core import http_errors
from db.models import Attendance, User


def record_attendance(db: Session, user: User, data: AttendanceCreate) -> AttendanceChange:
    return http_errors.run(lambda: attendance_service.record_attendance(db, user, data))


def summarize(db: Session, user: User) -> list[SubjectSummary]:
    return attendance_service.summarize(db, user)


def list_records(db: Session, user: User, subject_id: str) -> list[Attendance]:
    return http_errors.run(lambda: attendance_service.list_records(db, user, subject_id))


def update_record(db: Session, user: User, record_id: str, data: AttendanceUpdate) -> AttendanceChange:
    return http_errors.run(lambda: attendance_service.update_record(db, user, record_id, data))


def delete_record(db: Session, user: User, record_id: str) -> SubjectSummary:
    return http_errors.run(lambda: attendance_service.delete_record(db, user, record_id))
