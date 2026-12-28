from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from db.database import Base
from db.models.base import UUIDPrimaryKey


class XpEvent(UUIDPrimaryKey, Base):
    """One XP award. The unique rule means the same item can't earn XP twice (ADR-021)."""

    __tablename__ = "xp_events"
    __table_args__ = (
        UniqueConstraint("user_id", "source_type", "source_id", name="uq_xp_events_user_id_source_type_source_id"),
    )

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    source_type: Mapped[str] = mapped_column(String(30))  # "assignment" or "study_session"
    # Not a foreign key: the award stays after its assignment or session is deleted.
    source_id: Mapped[str] = mapped_column(String(36))
    points: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
