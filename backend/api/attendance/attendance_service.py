"""Attendance business rules and queries. Every query is limited to the signed-in student (ADR-011)."""
from datetime import datetime

from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api.attendance import attendance_calculations as calc
from api.attendance.attendance_schemas import (
    AttendanceChange,
    AttendanceCreate,
    AttendanceOut,
    AttendanceUpdate,
    SubjectSummary,
)
from core.config import get_settings
from core.exceptions import ConflictError, RuleViolationError
from db.models import Attendance, Subject, User
from db.ownership import get_owned_child, get_owned_subject
from db.timetable import next_class_dates
from utils.dates import today_for


def record_attendance(
    db: Session, user: User, data: AttendanceCreate, now: datetime | None = None
) -> AttendanceChange:
    subject = get_owned_subject(db, user, data.subject_id)
    if data.date > today_for(user, now):
        raise RuleViolationError("You can't log a class in the future.")
    record = Attendance(subject_id=subject.id, date=data.date, present=data.present)
    db.add(record)
    try:
        db.commit()
    except IntegrityError:
        # The database allows one record per subject per date, even for two requests at once.
        db.rollback()
        raise ConflictError(
            f"You've already logged {subject.name} for {data.date.day} {data.date:%b %Y}."
        ) from None
    return AttendanceChange(record=AttendanceOut.model_validate(record), summary=_summary_of(db, user, subject.id))


def list_records(db: Session, user: User, subject_id: str) -> list[Attendance]:
    """One subject's records, newest first (US-031)."""
    subject = get_owned_subject(db, user, subject_id)
    return list(db.scalars(select(Attendance).where(Attendance.subject_id == subject.id).order_by(Attendance.date.desc())))


def update_record(db: Session, user: User, record_id: str, data: AttendanceUpdate) -> AttendanceChange:
    record = get_owned_child(db, user, Attendance, record_id, "Attendance record")
    record.present = data.present
    db.commit()
    return AttendanceChange(
        record=AttendanceOut.model_validate(record), summary=_summary_of(db, user, record.subject_id)
    )


def delete_record(db: Session, user: User, record_id: str) -> SubjectSummary:
    """Deletes the record and returns its subject's recalculated summary."""
    record = get_owned_child(db, user, Attendance, record_id, "Attendance record")
    subject_id = record.subject_id
    db.delete(record)
    db.commit()
    return _summary_of(db, user, subject_id)


def summarize(db: Session, user: User, subject_id: str | None = None) -> list[SubjectSummary]:
    """Every subject A to Z, including those with nothing logged yet."""
    threshold = get_settings().attendance_threshold_percent
    total = func.count(Attendance.id)
    attended = func.coalesce(func.sum(case((Attendance.present.is_(True), 1), else_=0)), 0)
    query = (
        select(Subject.id, Subject.name, attended, total)
        .outerjoin(Attendance, Attendance.subject_id == Subject.id)
        .where(Subject.user_id == user.id)
        .group_by(Subject.id, Subject.name)
        .order_by(func.lower(Subject.name), Subject.id)
    )
    if subject_id is not None:
        query = query.where(Subject.id == subject_id)
    next_dates = next_class_dates(db, user)
    return [
        SubjectSummary(
            subject_id=id_,
            subject_name=name,
            attended=a,
            total=t,
            percentage=calc.percentage(a, t),
            classes_needed=calc.classes_needed(a, t, threshold),
            classes_can_miss=calc.classes_can_miss(a, t, threshold),
            status=calc.attendance_status(a, t, threshold),
            needs_warning=calc.needs_warning(a, t, threshold),
            threshold=threshold,
            next_class_date=next_dates.get(id_),
        )
        for id_, name, a, t in db.execute(query)
    ]


def _summary_of(db: Session, user: User, subject_id: str) -> SubjectSummary:
    return summarize(db, user, subject_id)[0]
