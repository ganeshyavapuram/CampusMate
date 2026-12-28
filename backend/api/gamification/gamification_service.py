"""Reward business logic. These functions never commit, so a reward is saved or undone together with
the action that earned it (GAME-03)."""
from sqlalchemy import update
from sqlalchemy.orm import Session

from db.models import GamificationRecord, XpEvent
from db.upsert import insert_if_new


def award_xp(db: Session, user_id: str, source_type: str, source_id: str, points: int) -> int:
    """Adds the points once per item and returns how many were added.

    The unique rule on xp_events decides, so completing, reopening and completing again earns
    nothing extra (ADR-021).
    """
    if not insert_if_new(db, XpEvent, user_id=user_id, source_type=source_type, source_id=source_id, points=points):
        return 0
    db.execute(
        update(GamificationRecord)
        .where(GamificationRecord.user_id == user_id)
        .values(xp_total=GamificationRecord.xp_total + points)
    )
    return points
