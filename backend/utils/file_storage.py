"""Keeps the original note files on local disk, in development only (ADR-014).

Set UPLOAD_DIR to an empty value on a host that wipes its disk; notes work without the file.
"""
import logging
import shutil
import uuid
from pathlib import Path

from core.config import get_settings

logger = logging.getLogger(__name__)


def save_file(user_id: str, extension: str, content: bytes) -> str | None:
    """Stores the file under a random name, never the student's, and returns its path inside UPLOAD_DIR."""
    root = _root()
    if root is None:
        return None
    relative = Path(user_id) / f"{uuid.uuid4()}{extension}"
    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    return relative.as_posix()


def delete_files(paths: list[str]) -> None:
    """Removes stored files. A file that is already gone is fine; a failure is logged, not raised."""
    root = _root()
    for path in paths if root else []:
        target = (root / path).resolve()
        if not target.is_relative_to(root.resolve()):
            logger.error("Refused to delete a file outside the upload folder.")
            continue
        try:
            target.unlink(missing_ok=True)
        except OSError:
            logger.exception("Could not delete a stored note file.")


def delete_user_files(user_id: str) -> None:
    root = _root()
    if root is not None and user_id:
        shutil.rmtree(root / user_id, ignore_errors=True)


def _root() -> Path | None:
    folder = get_settings().upload_dir
    return Path(folder) if folder else None
