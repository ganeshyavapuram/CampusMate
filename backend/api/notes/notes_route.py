"""Notes URLs."""
from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from sqlalchemy.orm import Session

from api.auth.auth_dependency import get_current_user
from api.notes import notes_controller
from api.notes.notes_schemas import AttemptCreate, AttemptHistory, AttemptResult, NoteDetail, NoteOut, NoteUpdate, QuestionOut
from db.database import get_db
from db.models import User

notes_router = APIRouter(prefix="/notes", tags=["notes"])


@notes_router.get("", response_model=list[NoteOut])
def list_notes(
    subject_id: str | None = None,
    q: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[NoteOut]:
    """The student's notes, newest first. Add ?subject_id= for one subject or ?q= to search the titles."""
    return notes_controller.list_notes(db, user, subject_id, q)


@notes_router.post("", response_model=NoteDetail, status_code=status.HTTP_201_CREATED)
def upload_note(
    subject_id: str = Form(),
    file: UploadFile = File(),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NoteDetail:
    """Uploads a PDF or .txt file up to 10 MB. 422 for any other file; 404 if the subject isn't the student's."""
    return notes_controller.upload_note(db, user, subject_id, file)


@notes_router.get("/{note_id}", response_model=NoteDetail)
def get_note(note_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> NoteDetail:
    return notes_controller.get_note(db, user, note_id)


@notes_router.patch("/{note_id}", response_model=NoteDetail)
def rename_note(
    note_id: str, data: NoteUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> NoteDetail:
    return notes_controller.rename_note(db, user, note_id, data)


@notes_router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Response:
    """Deletes the note with its summary, quiz, attempts and stored file."""
    notes_controller.delete_note(db, user, note_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@notes_router.post("/{note_id}/summary", response_model=NoteDetail)
def create_summary(
    note_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> NoteDetail:
    """Returns the note with its summary, asking the AI only if none is saved. 503 if the AI is unavailable."""
    return notes_controller.create_summary(db, user, note_id)


@notes_router.post("/{note_id}/quiz", response_model=list[QuestionOut])
def create_quiz(
    note_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[QuestionOut]:
    """Returns the note's 8 questions without answers, asking the AI only if no quiz is saved."""
    return notes_controller.create_quiz(db, user, note_id)


@notes_router.post(
    "/{note_id}/quiz/attempts", response_model=AttemptResult, status_code=status.HTTP_201_CREATED
)
def submit_attempt(
    note_id: str, data: AttemptCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> AttemptResult:
    """Marks and saves an attempt, and returns the right answer to every question."""
    return notes_controller.submit_attempt(db, user, note_id, data)


@notes_router.get("/{note_id}/quiz/attempts", response_model=AttemptHistory)
def list_attempts(
    note_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> AttemptHistory:
    """Past attempts, newest first, and the best one."""
    return notes_controller.list_attempts(db, user, note_id)


@notes_router.post("/{note_id}/summary/regenerate", response_model=NoteDetail)
def regenerate_summary(
    note_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> NoteDetail:
    """Replaces the summary with a new one. If the AI fails, the old one is unchanged."""
    return notes_controller.regenerate_summary(db, user, note_id)


@notes_router.post("/{note_id}/quiz/regenerate", response_model=list[QuestionOut])
def regenerate_quiz(
    note_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[QuestionOut]:
    """Replaces the quiz with a new one. If the AI fails, the old one is unchanged. Attempts are kept."""
    return notes_controller.regenerate_quiz(db, user, note_id)
