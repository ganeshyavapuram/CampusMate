"""Reward business logic. These functions never commit, so a reward is saved or undone together with
the action that earned it (GAME-03)."""
from datetime import date

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from api.gamification.gamification_rules import SEVEN_DAY_STREAK, STREAK_BADGE_DAYS, next_streak
from db.models import GamificationRecord, UserBadge, XpEvent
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


def get_record(db: Session, user_id: str) -> GamificationRecord:
    return db.scalar(select(GamificationRecord).where(GamificationRecord.user_id == user_id))


def record_activity(db: Session, user_id: str, today: date) -> int:
    """Counts today towards the streak and returns the new streak.

    Call it only when an assignment or study session is completed (US-035). `today` is the
    student's own day (ADR-020).
    """
    record = get_record(db, user_id)
    record.current_streak = next_streak(record.current_streak, record.last_activity_date, today)
    record.last_activity_date = today
    if record.current_streak >= STREAK_BADGE_DAYS:
        insert_if_new(db, UserBadge, user_id=user_id, badge_code=SEVEN_DAY_STREAK)
    db.flush()
    return record.current_streak
