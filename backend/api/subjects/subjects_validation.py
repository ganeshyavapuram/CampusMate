"""Pure subject rules: no database, no HTTP."""
from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def today_in(time_zone: str, now: datetime) -> date:
    """The student's calendar date at `now` (an aware datetime). An unknown zone falls back to UTC."""
    try:
        zone = ZoneInfo(time_zone)
    except (ZoneInfoNotFoundError, ValueError):
        zone = ZoneInfo("UTC")
    return now.astimezone(zone).date()


def exam_date_error(exam_date: date | None, today: date) -> str | None:
    """Why the exam date can't be saved, or None if it can. Today itself is allowed (US-006)."""
    if exam_date is not None and exam_date < today:
        return "The exam date can't be in the past."
    return None
