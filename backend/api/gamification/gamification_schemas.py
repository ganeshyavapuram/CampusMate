"""Response models for rewards (US-036 to US-038)."""
from datetime import datetime

from pydantic import BaseModel


class BadgeOut(BaseModel):
    code: str
    name: str
    condition: str
    earned_at: datetime | None


class RewardsOut(BaseModel):
    xp_total: int
    level: int
    xp_in_level: int
    xp_per_level: int
    xp_to_next_level: int
    current_streak: int
    badges: list[BadgeOut]
