import datetime as dt

from sqlalchemy import Date, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from db.database import Base
from db.models.base import UUIDPrimaryKey


class AiUsage(UUIDPrimaryKey, Base):
    """How many AI requests a student has made on one day (ADR-024)."""

    __tablename__ = "ai_usage"
    __table_args__ = (UniqueConstraint("user_id", "date", name="uq_ai_usage_user_id_date"),)

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    date: Mapped[dt.date] = mapped_column(Date)  # the student's own calendar day (ADR-020)
    count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
