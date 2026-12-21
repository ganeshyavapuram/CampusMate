"""Calls the subject service and turns its errors into HTTP responses."""
from collections.abc import Callable
from typing import TypeVar

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from api.subjects import subjects_service
from api.subjects.subjects_schemas import SubjectCreate, SubjectDeletePreview, SubjectUpdate
from core.exceptions import AppError, ConflictError, NotFoundError, RuleViolationError
from db.models import Subject, User

T = TypeVar("T")

_STATUS = {
    NotFoundError: status.HTTP_404_NOT_FOUND,
    ConflictError: status.HTTP_409_CONFLICT,
    RuleViolationError: status.HTTP_422_UNPROCESSABLE_CONTENT,
}


def _call(action: Callable[[], T]) -> T:
    try:
        return action()
    except AppError as error:
        raise HTTPException(_STATUS[type(error)], detail=error.message) from None


def list_subjects(db: Session, user: User) -> list[Subject]:
    return subjects_service.list_subjects(db, user)


def create_subject(db: Session, user: User, data: SubjectCreate) -> Subject:
    return _call(lambda: subjects_service.create_subject(db, user, data))


def update_subject(db: Session, user: User, subject_id: str, data: SubjectUpdate) -> Subject:
    return _call(lambda: subjects_service.update_subject(db, user, subject_id, data))


def delete_preview(db: Session, user: User, subject_id: str) -> SubjectDeletePreview:
    return _call(lambda: subjects_service.delete_preview(db, user, subject_id))


def delete_subject(db: Session, user: User, subject_id: str) -> None:
    _call(lambda: subjects_service.delete_subject(db, user, subject_id))
