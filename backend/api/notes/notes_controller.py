"""Calls the notes services and turns their errors into HTTP responses."""
from fastapi import UploadFile
from sqlalchemy.orm import Session

from api.notes import notes_service, quiz_service
from api.notes.notes_schemas import AttemptCreate, AttemptHistory, AttemptResult, NoteDetail, NoteOut, NoteUpdate, QuestionOut
from core import http_errors
from db.models import User
from utils.file_validation import MAX_BYTES


def list_notes(db: Session, user: User, subject_id: str | None, q: str | None) -> list[NoteOut]:
    return notes_service.list_notes(db, user, subject_id, q)


def get_note(db: Session, user: User, note_id: str) -> NoteDetail:
    return http_errors.run(lambda: notes_service.get_note(db, user, note_id))


def upload_note(db: Session, user: User, subject_id: str, file: UploadFile) -> NoteDetail:
    # One byte over the limit is enough to know the file is too large.
    content = file.file.read(MAX_BYTES + 1)
    return http_errors.run(lambda: notes_service.upload_note(db, user, subject_id, file.filename or "", content))


def create_summary(db: Session, user: User, note_id: str) -> NoteDetail:
    return http_errors.run(lambda: notes_service.create_summary(db, user, note_id))


def create_quiz(db: Session, user: User, note_id: str) -> list[QuestionOut]:
    return http_errors.run(lambda: quiz_service.create_quiz(db, user, note_id))


def submit_attempt(db: Session, user: User, note_id: str, data: AttemptCreate) -> AttemptResult:
    return http_errors.run(lambda: quiz_service.submit_attempt(db, user, note_id, data.answers))


def list_attempts(db: Session, user: User, note_id: str) -> AttemptHistory:
    return http_errors.run(lambda: quiz_service.list_attempts(db, user, note_id))


def rename_note(db: Session, user: User, note_id: str, data: NoteUpdate) -> NoteDetail:
    return http_errors.run(lambda: notes_service.rename_note(db, user, note_id, data.title))


def delete_note(db: Session, user: User, note_id: str) -> None:
    http_errors.run(lambda: notes_service.delete_note(db, user, note_id))


def regenerate_summary(db: Session, user: User, note_id: str) -> NoteDetail:
    return http_errors.run(lambda: notes_service.regenerate_summary(db, user, note_id))


def regenerate_quiz(db: Session, user: User, note_id: str) -> list[QuestionOut]:
    return http_errors.run(lambda: quiz_service.regenerate_quiz(db, user, note_id))
