"""Checks on uploaded note files (US-023, ADR-015)."""
from pathlib import PurePath

from core.exceptions import RuleViolationError

MAX_MB = 10
MAX_BYTES = MAX_MB * 1024 * 1024

TYPE_ERROR = "This file type isn't supported. Upload a PDF or a plain-text (.txt) file."
SIZE_ERROR = f"This file is too large. The limit is {MAX_MB} MB."


def check_note_file(filename: str, content: bytes) -> str:
    """Returns ".pdf" or ".txt", or raises. The content must match, so a renamed .exe is refused too."""
    if len(content) > MAX_BYTES:
        raise RuleViolationError(SIZE_ERROR)
    extension = PurePath(filename).suffix.lower()
    if extension not in (".pdf", ".txt"):
        raise RuleViolationError(TYPE_ERROR)
    if not content.strip():
        raise RuleViolationError("This file is empty.")
    is_pdf = b"%PDF-" in content[:1024]
    looks_right = is_pdf if extension == ".pdf" else not is_pdf and not _is_binary(content)
    if not looks_right:
        raise RuleViolationError(TYPE_ERROR)
    return extension


def _is_binary(content: bytes) -> bool:
    if content.startswith((b"\xff\xfe", b"\xfe\xff")):  # UTF-16, as saved by Windows Notepad
        return False
    return b"\x00" in content
