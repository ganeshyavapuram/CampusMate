"""The one place that decides what "today" is: the student's own calendar day, not the server's (ADR-020)."""
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from db.models import User


def utc_now() -> datetime:
    return datetime.now(UTC)


def local_time(time_zone: str, now: datetime) -> datetime:
    """`now` (an aware datetime) on the student's clock. An unknown zone falls back to UTC."""
    try:
        zone = ZoneInfo(time_zone)
    except (ZoneInfoNotFoundError, ValueError):
        zone = ZoneInfo("UTC")
    return now.astimezone(zone)


def today_in(time_zone: str, now: datetime) -> date:
    return local_time(time_zone, now).date()


def now_for(user: User, now: datetime | None = None) -> datetime:
    return local_time(user.time_zone, now or utc_now())


def today_for(user: User, now: datetime | None = None) -> date:
    """The student's calendar date. Pass `now` only in tests."""
    return now_for(user, now).date()
