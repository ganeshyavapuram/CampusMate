"""Ownership checks shared by every feature (ADR-011).

Someone else's record is treated as missing, so the answer never reveals that it exists.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.exceptions import NotFoundError
from db.models import Subject, User


def get_owned_subject(db: Session, user: User, subject_id: str) -> Subject:
    subject = db.scalar(select(Subject).where(Subject.id == subject_id, Subject.user_id == user.id))
    if subject is None:
        raise NotFoundError("Subject not found.")
    return subject


def get_owned_child(db: Session, user: User, model, record_id: str, label: str):
    """A record that hangs off one of the student's subjects, such as an assignment or a note."""
    record = db.scalar(
        select(model).join(Subject, model.subject_id == Subject.id).where(model.id == record_id, Subject.user_id == user.id)
    )
    if record is None:
        raise NotFoundError(f"{label} not found.")
    return record
