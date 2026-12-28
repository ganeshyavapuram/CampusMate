from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from db.database import Base
from db.models.base import UUIDPrimaryKey


class QuizAttempt(UUIDPrimaryKey, Base):
    """One submitted quiz and its score (US-019, US-020)."""

    __tablename__ = "quiz_attempts"
    __table_args__ = (CheckConstraint("total > 0 AND score BETWEEN 0 AND total", name="score"),)

    note_id: Mapped[str] = mapped_column(String(36), ForeignKey("notes.id", ondelete="CASCADE"), index=True)
    score: Mapped[int] = mapped_column(Integer)
    total: Mapped[int] = mapped_column(Integer)
    taken_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
