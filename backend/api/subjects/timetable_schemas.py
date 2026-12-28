"""Request and response models for the weekly class timetable (US-007)."""
import datetime as dt
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field, PlainSerializer, model_validator


def _wall_clock(value: dt.time) -> dt.time:
    if value.tzinfo is not None:
        raise ValueError("Send the time without a time zone, for example 18:00.")
    return value.replace(second=0, microsecond=0)


ClassTime = Annotated[dt.time, AfterValidator(_wall_clock)]
ClassTimeOut = Annotated[dt.time, PlainSerializer(lambda value: value.strftime("%H:%M"), return_type=str)]
Weekday = Annotated[int, Field(ge=0, le=6, description="0 = Monday ... 6 = Sunday")]


class SlotCreate(BaseModel):
    subject_id: str
    weekday: Weekday
    start_time: ClassTime
    end_time: ClassTime


class SlotUpdate(BaseModel):
    """Only the fields sent are changed."""

    subject_id: str | None = None
    weekday: Weekday | None = None
    start_time: ClassTime | None = None
    end_time: ClassTime | None = None

    @model_validator(mode="after")
    def _nothing_is_null(self) -> "SlotUpdate":
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} can't be null")
        return self


class SlotOut(BaseModel):
    id: str
    subject_id: str
    subject_name: str
    weekday: int
    start_time: ClassTimeOut
    end_time: ClassTimeOut
