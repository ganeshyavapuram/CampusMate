from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from db.database import Base
from db.models.base import UUIDPrimaryKey


class GamificationRecord(UUIDPrimaryKey, Base):
    """One per student. Earned badges live in UserBadge (ADR-009)."""

    __tablename__ = "gamification_records"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    xp_total: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    current_streak: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    # The student's own day of their last completed assignment or session. Read the streak through
    # gamification_rules.streak_on(), which shows 0 once a whole day has been missed.
    last_activity_date: Mapped[date | None] = mapped_column(Date)
