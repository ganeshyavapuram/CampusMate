"""Pure assignment rules: no database, no HTTP."""
from datetime import date, timedelta


def due_date_error(due_date: date, today: date) -> str | None:
    """Why the due date can't be saved, or None if it can. Today itself is allowed (US-024)."""
    if due_date < today:
        return "The due date can't be in the past."
    return None


def is_due_soon(status: str, due_date: date, today: date) -> bool:
    """Still to do and due today or tomorrow (US-027)."""
    return status == "pending" and today <= due_date <= today + timedelta(days=1)


def is_overdue(status: str, due_date: date, today: date) -> bool:
    """Still to do and due before today (US-028)."""
    return status == "pending" and due_date < today
