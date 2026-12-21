"""Calls the subject service and turns its errors into HTTP responses."""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from api.subjects import subjects_service
from api.subjects.subjects_schemas import SubjectCreate
from core.exceptions import ConflictError, RuleViolationError
from db.models import Subject, User


def list_subjects(db: Session, user: User) -> list[Subject]:
    return subjects_service.list_subjects(db, user)


def create_subject(db: Session, user: User, data: SubjectCreate) -> Subject:
    try:
        return subjects_service.create_subject(db, user, data)
    except ConflictError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=error.message) from None
    except RuleViolationError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=error.message) from None
