"""Weekly class timetable URLs."""
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from api.auth.auth_dependency import get_current_user
from api.subjects import timetable_controller
from api.subjects.timetable_schemas import SlotCreate, SlotOut, SlotUpdate
from db.database import get_db
from db.models import User

timetable_router = APIRouter(prefix="/timetable", tags=["timetable"])


@timetable_router.get("", response_model=list[SlotOut])
def list_slots(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[SlotOut]:
    """The whole week, Monday first and in start-time order."""
    return timetable_controller.list_slots(db, user)


@timetable_router.get("/today", response_model=list[SlotOut])
def todays_slots(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[SlotOut]:
    """Today's classes in start-time order, using the student's time zone."""
    return timetable_controller.todays_slots(db, user)


@timetable_router.post("", response_model=SlotOut, status_code=status.HTTP_201_CREATED)
def create_slot(
    data: SlotCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> SlotOut:
    """Adds a class. 422 if it doesn't end after it starts; 409, naming the other class, if it overlaps one."""
    return timetable_controller.create_slot(db, user, data)


@timetable_router.patch("/{slot_id}", response_model=SlotOut)
def update_slot(
    slot_id: str, data: SlotUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> SlotOut:
    return timetable_controller.update_slot(db, user, slot_id, data)


@timetable_router.delete("/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_slot(slot_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Response:
    timetable_controller.delete_slot(db, user, slot_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
