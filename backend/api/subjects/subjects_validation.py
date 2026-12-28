"""Pure subject rules: no database, no HTTP."""
from datetime import date


def exam_date_error(exam_date: date | None, today: date) -> str | None:
    """Why the exam date can't be saved, or None if it can. Today itself is allowed (US-006)."""
    if exam_date is not None and exam_date < today:
        return "The exam date can't be in the past."
    return None
