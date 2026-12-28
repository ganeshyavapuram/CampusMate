"""The one place that decides what "today" is: the student's own calendar day, not the server's (ADR-020)."""
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from db.models import User


def utc_now() -> datetime:
    return datetime.now(UTC)


def is_time_zone(name: str) -> bool:
    """Whether this is a real IANA time zone, such as Asia/Kolkata."""
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):  # OSError: a folder such as "Asia"
        return False
    return True


def local_time(time_zone: str, now: datetime) -> datetime:
    """`now` (an aware datetime) on the student's clock. An unknown zone falls back to UTC."""
    return now.astimezone(ZoneInfo(time_zone if is_time_zone(time_zone) else "UTC"))


def today_in(time_zone: str, now: datetime) -> date:
    return local_time(time_zone, now).date()


def now_for(user: User, now: datetime | None = None) -> datetime:
    return local_time(user.time_zone, now or utc_now())


def today_for(user: User, now: datetime | None = None) -> date:
    """The student's calendar date. Pass `now` only in tests."""
    return now_for(user, now).date()
