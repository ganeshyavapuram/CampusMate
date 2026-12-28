"""Request and response models for the auth feature."""
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, model_validator

from utils.dates import is_time_zone


class FirebaseUser(BaseModel):
    """The caller, as proved by a verified Firebase ID token."""

    uid: str
    email: str | None = None
    name: str | None = None


class MeResponse(BaseModel):
    uid: str
    name: str
    email: str


def _known_time_zone(name: str) -> str:
    if not is_time_zone(name):
        raise ValueError("Unknown time zone. Use an IANA name such as Asia/Kolkata.")
    return name


# Surrounding spaces are removed first, so "   " counts as empty and is rejected.
DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
StudyHours = Annotated[float, Field(ge=0.5, le=12, multiple_of=0.5)]
TimeZone = Annotated[str, StringConstraints(min_length=1, max_length=64), AfterValidator(_known_time_zone)]


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    email: str
    daily_study_hours: float | None
    time_zone: str


class ProfileUpdate(BaseModel):
    """Only the fields sent are changed (US-003, US-011)."""

    name: DisplayName | None = None
    daily_study_hours: StudyHours | None = None
    time_zone: TimeZone | None = None

    @model_validator(mode="after")
    def _nothing_is_null(self) -> "ProfileUpdate":
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} can't be null")
        return self
