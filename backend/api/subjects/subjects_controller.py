"""Calls the subject service and turns its errors into HTTP responses."""
from sqlalchemy.orm import Session

from api.subjects import subjects_service
from api.subjects.subjects_schemas import SubjectCreate, SubjectDeletePreview, SubjectUpdate
from core import http_errors
from db.models import Subject, User

def list_subjects(db: Session, user: User) -> list[Subject]:
    return subjects_service.list_subjects(db, user)


def create_subject(db: Session, user: User, data: SubjectCreate) -> Subject:
    return http_errors.run(lambda: subjects_service.create_subject(db, user, data))


def update_subject(db: Session, user: User, subject_id: str, data: SubjectUpdate) -> Subject:
    return http_errors.run(lambda: subjects_service.update_subject(db, user, subject_id, data))


def delete_preview(db: Session, user: User, subject_id: str) -> SubjectDeletePreview:
    return http_errors.run(lambda: subjects_service.delete_preview(db, user, subject_id))


def delete_subject(db: Session, user: User, subject_id: str) -> None:
    http_errors.run(lambda: subjects_service.delete_subject(db, user, subject_id))
