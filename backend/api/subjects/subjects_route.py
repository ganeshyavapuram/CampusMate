"""Subject URLs."""
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from api.auth.auth_dependency import get_current_user
from api.subjects import subjects_controller
from api.subjects.subjects_schemas import SubjectCreate, SubjectDeletePreview, SubjectOut, SubjectUpdate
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


@subjects_router.patch("/{subject_id}", response_model=SubjectOut)
def update_subject(
    subject_id: str, data: SubjectUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Subject:
    """Changes only the fields sent. 404 if not the student's; 409 if the new name is taken; 422 for a past date."""
    return subjects_controller.update_subject(db, user, subject_id, data)


@subjects_router.get("/{subject_id}/delete-preview", response_model=SubjectDeletePreview)
def delete_preview(
    subject_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> SubjectDeletePreview:
    """How many records deleting this subject would also remove, for the confirmation dialog."""
    return subjects_controller.delete_preview(db, user, subject_id)


@subjects_router.delete("/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subject(
    subject_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Response:
    """Deletes the subject and all its assignments, notes, study sessions and attendance (ADR-023)."""
    subjects_controller.delete_subject(db, user, subject_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
