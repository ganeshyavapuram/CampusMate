"""Request and response models for notes (US-017 to US-023)."""
from pydantic import BaseModel

from core.schema_types import UtcDateTime


class NoteOut(BaseModel):
    """A row in the notes list."""

    id: str
    subject_id: str
    subject_name: str
    title: str
    uploaded_at: UtcDateTime


class NoteDetail(NoteOut):
    summary: str | None
    is_shortened: bool  # the AI only reads the first part of a long note
