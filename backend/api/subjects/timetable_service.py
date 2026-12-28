"""Class timetable rules and queries. Every query is limited to the signed-in student (ADR-011)."""
from datetime import datetime, time

from sqlalchemy.orm import Session

from api.subjects.timetable_schemas import SlotCreate, SlotOut, SlotUpdate
from core.exceptions import ConflictError, RuleViolationError
from db import timetable
from db.models import ClassSchedule, User
from db.ownership import get_owned_child, get_owned_subject


def list_slots(db: Session, user: User) -> list[SlotOut]:
    return [_to_out(slot, name) for slot, name in timetable.slots_for(db, user)]


def todays_slots(db: Session, user: User, now: datetime | None = None) -> list[SlotOut]:
    return [_to_out(slot, name) for slot, name in timetable.todays_slots(db, user, now)]


def create_slot(db: Session, user: User, data: SlotCreate) -> SlotOut:
    subject = get_owned_subject(db, user, data.subject_id)
    _check_slot(db, user, data.weekday, data.start_time, data.end_time)
    slot = ClassSchedule(**data.model_dump())
    db.add(slot)
    db.commit()
    return _to_out(slot, subject.name)


def update_slot(db: Session, user: User, slot_id: str, data: SlotUpdate) -> SlotOut:
    slot = get_owned_child(db, user, ClassSchedule, slot_id, "Class")
    new = {
        field: getattr(slot, field) for field in ("subject_id", "weekday", "start_time", "end_time")
    } | data.model_dump(exclude_unset=True)
    subject = get_owned_subject(db, user, new["subject_id"])
    _check_slot(db, user, new["weekday"], new["start_time"], new["end_time"], ignore_id=slot.id)
    for field, value in new.items():
        setattr(slot, field, value)
    db.commit()
    return _to_out(slot, subject.name)


def delete_slot(db: Session, user: User, slot_id: str) -> None:
    db.delete(get_owned_child(db, user, ClassSchedule, slot_id, "Class"))
    db.commit()


def _check_slot(
    db: Session, user: User, weekday: int, start: time, end: time, ignore_id: str | None = None
) -> None:
    if end <= start:
        raise RuleViolationError("The end time must be after the start time.")
    for other, name in timetable.slots_for(db, user, weekday=weekday):
        # Back-to-back classes, where one ends as the next starts, don't overlap.
        if other.id != ignore_id and start < other.end_time and other.start_time < end:
            raise ConflictError(f"This overlaps {name}, {other.start_time:%H:%M} to {other.end_time:%H:%M}.")


def _to_out(slot: ClassSchedule, subject_name: str) -> SlotOut:
    return SlotOut(
        id=slot.id,
        subject_id=slot.subject_id,
        subject_name=subject_name,
        weekday=slot.weekday,
        start_time=slot.start_time,
        end_time=slot.end_time,
    )
