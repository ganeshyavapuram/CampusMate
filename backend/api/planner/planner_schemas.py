"""Request and response models for the study planner (US-010 to US-015)."""
import datetime as dt
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from api.gamification.gamification_schemas import CompletionReward

SessionStatus = Literal["planned", "completed", "missed"]


class GenerateRequest(BaseModel):
    subject_ids: list[str] = Field(min_length=1)
    daily_hours: Annotated[float, Field(ge=0.5, le=12, multiple_of=0.5)]


class PlannedSession(BaseModel):
    """One session as the AI must send it."""

    date: dt.date
    subject_id: str
    duration_minutes: int


class SessionOut(BaseModel):
    id: str
    subject_id: str
    subject_name: str
    scheduled_date: dt.date
    duration_minutes: int
    status: SessionStatus
    not_marked: bool  # still planned although its day has passed (US-013)


class SessionCompleted(SessionOut):
    reward: CompletionReward


class MissedOut(BaseModel):
    session: SessionOut
    replanned: bool  # False: the old plan is unchanged; send the request again to retry
    message: str | None


class RegeneratePreview(BaseModel):
    sessions_to_replace: int
