"""Field types shared by the features' response models."""
from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value


# SQLite forgets the time zone, so without this the browser would read a stored UTC time as local time.
UtcDateTime = Annotated[datetime, AfterValidator(_as_utc)]
