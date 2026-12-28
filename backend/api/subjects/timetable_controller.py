"""Calls the timetable service and turns its errors into HTTP responses."""
from sqlalchemy.orm import Session

from api.subjects import timetable_service
from api.subjects.timetable_schemas import SlotCreate, SlotOut, SlotUpdate
from core import http_errors
from db.models import User


def list_slots(db: Session, user: User) -> list[SlotOut]:
    return timetable_service.list_slots(db, user)


def todays_slots(db: Session, user: User) -> list[SlotOut]:
    return timetable_service.todays_slots(db, user)


def create_slot(db: Session, user: User, data: SlotCreate) -> SlotOut:
    return http_errors.run(lambda: timetable_service.create_slot(db, user, data))


def update_slot(db: Session, user: User, slot_id: str, data: SlotUpdate) -> SlotOut:
    return http_errors.run(lambda: timetable_service.update_slot(db, user, slot_id, data))


def delete_slot(db: Session, user: User, slot_id: str) -> None:
    http_errors.run(lambda: timetable_service.delete_slot(db, user, slot_id))
