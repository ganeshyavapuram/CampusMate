"""Notes business rules. Every query is limited to the signed-in student (ADR-011)."""
from pathlib import PurePath

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.notes.notes_prompts import is_too_long, summary_prompt
from api.notes.notes_schemas import NoteDetail, NoteOut
from db.models import Note, Subject, User
from db.ownership import get_owned_child, get_owned_subject
from utils.ai_quota import ask_ai_for
from utils.dates import utc_now
from utils.file_storage import delete_files, save_file
from utils.file_validation import check_note_file
from utils.text_extract import extract_text


def list_notes(db: Session, user: User, subject_id: str | None = None, q: str | None = None) -> list[NoteOut]:
    """The student's notes, newest first, optionally for one subject or with `q` in the title (US-021)."""
    query = (
        select(Note.id, Note.subject_id, Subject.name.label("subject_name"), Note.title, Note.uploaded_at)
        .join(Subject, Note.subject_id == Subject.id)
        .where(Subject.user_id == user.id)
        .order_by(Note.uploaded_at.desc(), Note.title, Note.id)
    )
    if subject_id is not None:
        query = query.where(Note.subject_id == subject_id)
    if q and q.strip():
        query = query.where(Note.title.icontains(q.strip(), autoescape=True))
    return [NoteOut(**row._mapping) for row in db.execute(query)]


def get_note(db: Session, user: User, note_id: str) -> NoteDetail:
    return _to_detail(db, find_note(db, user, note_id))


def upload_note(db: Session, user: User, subject_id: str, filename: str, content: bytes) -> NoteDetail:
    """Checks the file and reads its text, then saves the note. Nothing is saved for a rejected file (US-023)."""
    subject = get_owned_subject(db, user, subject_id)
    extension = check_note_file(filename, content)
    text = extract_text(content, extension)
    stored = save_file(user.id, extension, content)
    note = Note(
        subject_id=subject.id,
        title=_title_from(filename),
        file_url=stored,
        extracted_text=text,
        uploaded_at=utc_now(),
    )
    db.add(note)
    try:
        db.commit()
    except Exception:
        delete_files([stored] if stored else [])
        raise
    return _to_detail(db, note)


def rename_note(db: Session, user: User, note_id: str, title: str) -> NoteDetail:
    note = find_note(db, user, note_id)
    note.title = title
    db.commit()
    return _to_detail(db, note)


def delete_note(db: Session, user: User, note_id: str) -> None:
    """Deletes the note with its summary, quiz, attempts (ON DELETE CASCADE) and stored file."""
    note = find_note(db, user, note_id)
    stored = note.file_url
    db.delete(note)
    db.commit()
    delete_files([stored] if stored else [])


def create_summary(db: Session, user: User, note_id: str) -> NoteDetail:
    """The saved summary, or a new one if there is none yet (US-017)."""
    note = find_note(db, user, note_id)
    if note.ai_summary is None:
        note = _generate_summary(db, user, note)
    return _to_detail(db, note)


def regenerate_summary(db: Session, user: User, note_id: str) -> NoteDetail:
    """A new summary. The old one stays if the AI fails (US-022)."""
    return _to_detail(db, _generate_summary(db, user, find_note(db, user, note_id)))


def _generate_summary(db: Session, user: User, note: Note) -> Note:
    note_id = note.id
    summary = ask_ai_for(db, user, summary_prompt(note.extracted_text or ""))
    note = find_note(db, user, note_id)  # it may have been deleted while the AI was answering
    note.ai_summary = summary.replace("\x00", "")
    db.commit()
    return note


def find_note(db: Session, user: User, note_id: str) -> Note:
    return get_owned_child(db, user, Note, note_id, "Note")


def _title_from(filename: str) -> str:
    """The file's own name; some browsers send a whole path."""
    return PurePath(filename.replace("\\", "/")).name[:150]


def _to_detail(db: Session, note: Note) -> NoteDetail:
    return NoteDetail(
        id=note.id,
        subject_id=note.subject_id,
        subject_name=db.get(Subject, note.subject_id).name,
        title=note.title,
        uploaded_at=note.uploaded_at,
        summary=note.ai_summary,
        is_shortened=is_too_long(note.extracted_text or ""),
    )
