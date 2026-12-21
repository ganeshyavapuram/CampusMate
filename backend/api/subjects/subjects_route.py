"""Subject URLs."""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from api.auth.auth_dependency import get_current_user
from api.subjects import subjects_controller
from api.subjects.subjects_schemas import SubjectCreate, SubjectOut
from db.database import get_db
from db.models import Subject, User

subjects_router = APIRouter(prefix="/subjects", tags=["subjects"])


@subjects_router.get("", response_model=list[SubjectOut])
def list_subjects(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[Subject]:
    """The signed-in student's subjects, A to Z."""
    return subjects_controller.list_subjects(db, user)


@subjects_router.post("", response_model=SubjectOut, status_code=status.HTTP_201_CREATED)
def create_subject(
    data: SubjectCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Subject:
    """Adds a subject. 422 for an empty or over-long name or a past exam date; 409 if the name is taken."""
    return subjects_controller.create_subject(db, user, data)
