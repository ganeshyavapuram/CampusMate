"""Response models for rewards (US-036 to US-038)."""
from pydantic import BaseModel

from core.schema_types import UtcDateTime


class BadgeOut(BaseModel):
    code: str
    name: str
    condition: str
    earned_at: UtcDateTime | None


class RewardsOut(BaseModel):
    xp_total: int
    level: int
    xp_in_level: int
    xp_per_level: int
    xp_to_next_level: int
    current_streak: int
    badges: list[BadgeOut]


class CompletionReward(BaseModel):
    """What finishing an item earned, so the page can say "+20 XP" and "Badge unlocked"."""

    xp_awarded: int = 0
    new_badges: list[str] = []
