"""Counts each student's AI requests per day, so one student can't use up the shared quota (ADR-024)."""
from sqlalchemy import update
from sqlalchemy.orm import Session

from core.config import get_settings
from core.exceptions import AILimitReachedError, AIUnavailableError
from db.models import AiUsage, User
from db.upsert import insert_if_new
from utils import ai_client
from utils.dates import today_for


def ask_ai_for(db: Session, user: User, prompt: str) -> str:
    """What services call: counts the request, then sends it.

    The count is committed before the AI is asked, so no database lock is held while waiting and a
    failed request still counts. Call this before making any other change in the session.
    """
    if not ai_client.is_configured():
        raise AIUnavailableError()  # nothing would reach the AI, so nothing is counted
    use_ai_quota(db, user)
    return ai_client.ask_ai(prompt)


def use_ai_quota(db: Session, user: User) -> None:
    today = today_for(user)
    limit = get_settings().ai_daily_limit
    insert_if_new(db, AiUsage, user_id=user.id, date=today, count=0)
    # One statement checks and adds, so two requests at once can't both take the last one.
    counted = db.execute(
        update(AiUsage)
        .where(AiUsage.user_id == user.id, AiUsage.date == today, AiUsage.count < limit)
        .values(count=AiUsage.count + 1)
    )
    db.commit()
    if counted.rowcount == 0:
        raise AILimitReachedError(
            f"You've used all {limit} AI requests for today. The limit resets at midnight ({user.time_zone} time)."
        )
