"""Reward business logic. These functions never commit, so a reward is saved or undone together with
the action that earned it (GAME-03)."""
from datetime import date, datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from api.gamification import gamification_rules as rules
from api.gamification.gamification_schemas import BadgeOut, CompletionReward, RewardsOut
from db.models import GamificationRecord, Note, QuizAttempt, Subject, User, UserBadge, XpEvent
from db.upsert import insert_if_new
from utils.dates import today_for

SOURCE_ASSIGNMENT = "assignment"
SOURCE_SESSION = "study_session"
POINTS = {SOURCE_ASSIGNMENT: rules.XP_ASSIGNMENT, SOURCE_SESSION: rules.XP_SESSION}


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


def reward_completion(db: Session, user: User, source_type: str, source_id: str, today: date) -> CompletionReward:
    """XP, streak and badges for finishing one assignment or study session.

    Call it in the same transaction that sets the status, then commit once. An item that was
    reopened and completed again has had its reward, so it adds nothing, not even to the streak.
    """
    xp = award_xp(db, user.id, source_type, source_id, POINTS[source_type])
    if xp == 0:
        return CompletionReward()
    record_activity(db, user.id, today)
    return CompletionReward(xp_awarded=xp, new_badges=check_badges(db, user.id))


def record_activity(db: Session, user_id: str, today: date) -> int:
    """Counts today towards the streak and returns the new streak.

    Call it only when an assignment or study session is completed (US-035). `today` is the
    student's own day (ADR-020).
    """
    record = get_record(db, user_id)
    record.current_streak = rules.next_streak(record.current_streak, record.last_activity_date, today)
    record.last_activity_date = today
    db.flush()
    return record.current_streak


def check_badges(db: Session, user_id: str) -> list[str]:
    """Adds every badge whose condition is newly met and returns the new badges' names."""
    db.flush()  # so the queries below see whatever has just been completed
    progress = _progress(db, user_id)
    return [
        badge.name
        for badge in rules.BADGES
        if badge.is_met(progress) and insert_if_new(db, UserBadge, user_id=user_id, badge_code=badge.code)
    ]


def get_rewards(db: Session, user: User, now: datetime | None = None) -> RewardsOut:
    """XP, level, streak and all badges; badges not earned yet have no date (US-037, US-038)."""
    record = get_record(db, user.id)
    earned = {b.badge_code: b.earned_at for b in db.scalars(select(UserBadge).where(UserBadge.user_id == user.id))}
    return RewardsOut(
        xp_total=record.xp_total,
        level=rules.level_for(record.xp_total),
        xp_in_level=record.xp_total % rules.XP_PER_LEVEL,
        xp_per_level=rules.XP_PER_LEVEL,
        xp_to_next_level=rules.xp_to_next_level(record.xp_total),
        current_streak=rules.streak_on(record.current_streak, record.last_activity_date, today_for(user, now)),
        badges=[
            BadgeOut(code=b.code, name=b.name, condition=b.condition, earned_at=earned.get(b.code))
            for b in rules.BADGES
        ],
    )


def _progress(db: Session, user_id: str) -> rules.Progress:
    # XP events outlive the item that earned them, so deleting a completed assignment keeps its credit.
    completed = dict(
        db.execute(
            select(XpEvent.source_type, func.count()).where(XpEvent.user_id == user_id).group_by(XpEvent.source_type)
        ).all()
    )
    perfect = db.scalar(
        select(func.count())
        .select_from(QuizAttempt)
        .join(Note, QuizAttempt.note_id == Note.id)
        .join(Subject, Note.subject_id == Subject.id)
        .where(Subject.user_id == user_id, QuizAttempt.score == QuizAttempt.total)
    )
    return rules.Progress(
        streak=get_record(db, user_id).current_streak,
        assignments_completed=completed.get(SOURCE_ASSIGNMENT, 0),
        sessions_completed=completed.get(SOURCE_SESSION, 0),
        perfect_quizzes=perfect,
    )
