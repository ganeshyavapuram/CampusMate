import datetime as dt

from sqlalchemy import Date, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from db.database import Base
from db.models.base import UUIDPrimaryKey


class DailySuggestion(UUIDPrimaryKey, Base):
    """The dashboard's AI suggestion, made at most once per student per day (ADR-012)."""

    __tablename__ = "daily_suggestions"
    __table_args__ = (UniqueConstraint("user_id", "date", name="uq_daily_suggestions_user_id_date"),)

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    date: Mapped[dt.date] = mapped_column(Date)  # the student's own calendar day (ADR-020)
    text: Mapped[str] = mapped_column(Text)
