"""Timetable queries used by more than one feature (subjects, attendance, dashboard)."""
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import ClassSchedule, Subject, User
from utils.dates import now_for


def slots_for(db: Session, user: User, weekday: int | None = None) -> list[tuple[ClassSchedule, str]]:
    """The student's class slots with their subject names, Monday first and in start-time order."""
    query = (
        select(ClassSchedule, Subject.name)
        .join(Subject, ClassSchedule.subject_id == Subject.id)
        .where(Subject.user_id == user.id)
        .order_by(ClassSchedule.weekday, ClassSchedule.start_time)
    )
    if weekday is not None:
        query = query.where(ClassSchedule.weekday == weekday)
    return [(slot, name) for slot, name in db.execute(query)]


def todays_slots(db: Session, user: User, now: datetime | None = None) -> list[tuple[ClassSchedule, str]]:
    """Today's classes, where today is the student's own day (ADR-020)."""
    return slots_for(db, user, weekday=now_for(user, now).weekday())


def next_class_dates(db: Session, user: User, now: datetime | None = None) -> dict[str, date]:
    """Subject id -> the date of its next class that hasn't started yet."""
    local = now_for(user, now)
    dates: dict[str, date] = {}
    for slot, _ in slots_for(db, user):
        days_ahead = (slot.weekday - local.weekday()) % 7
        if days_ahead == 0 and slot.start_time <= local.time():
            days_ahead = 7
        day = local.date() + timedelta(days=days_ahead)
        dates[slot.subject_id] = min(day, dates.get(slot.subject_id, day))
    return dates
