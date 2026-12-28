"""Turns an uploaded PDF or text file into plain text (ADR-015)."""
import io
import logging

from pypdf import PdfReader

from core.exceptions import RuleViolationError

logger = logging.getLogger(__name__)

NO_TEXT = (
    "No readable text found in this file. It may be a scanned document or a photo; "
    "only typed PDF and text files work."
)
LOCKED = "This PDF is protected with a password. Upload a copy without one."


def extract_text(content: bytes, extension: str) -> str:
    """The file's text, or RuleViolationError if there is none to read."""
    text = _pdf_text(content) if extension == ".pdf" else _decode(content)
    # PostgreSQL can't store NUL characters, which some PDFs contain.
    text = text.replace("\x00", "").strip()
    if not any(character.isalnum() for character in text):
        raise RuleViolationError(NO_TEXT)
    return text


def _pdf_text(content: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted and not reader.decrypt(""):
            raise RuleViolationError(LOCKED)
        return "\n\n".join(page.extract_text() for page in reader.pages)
    except RuleViolationError:
        raise
    except Exception:  # pypdf raises many kinds of error for damaged files
        logger.warning("A PDF could not be read.", exc_info=True)
        raise RuleViolationError("This PDF couldn't be read. It may be damaged.") from None


def _decode(content: bytes) -> str:
    if content.startswith((b"\xff\xfe", b"\xfe\xff")):
        return content.decode("utf-16", errors="replace")
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return content.decode("cp1252", errors="replace")  # older Windows text files
