"""Pure assignment rules: no database, no HTTP."""
from datetime import date


def due_date_error(due_date: date, today: date) -> str | None:
    """Why the due date can't be saved, or None if it can. Today itself is allowed (US-024)."""
    if due_date < today:
        return "The due date can't be in the past."
    return None
