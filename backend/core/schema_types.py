"""Field types shared by the features' response models."""
from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


# SQLite forgets the time zone, so without this the browser would read a stored UTC time as local time.
# PostgreSQL returns times in the server's zone; they are sent as UTC too, so both databases answer the same.
UtcDateTime = Annotated[datetime, AfterValidator(_as_utc)]
