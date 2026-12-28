"""The AI study suggestion, made at most once per student per day (US-009, ADR-012)."""
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.dashboard.dashboard_prompts import suggestion_prompt
from core.exceptions import AIUnavailableError
from db.models import Assignment, DailySuggestion, Subject, User
from db.upsert import insert_if_new
from utils.ai_quota import ask_ai_for
from utils.dates import today_for

MAX_LENGTH = 300
MAX_ASSIGNMENTS = 10


def get_suggestion(db: Session, user: User, now: datetime | None = None) -> str | None:
    """Today's saved suggestion, or a new one. None for a student without subjects."""
    today = today_for(user, now)
    saved = _saved(db, user, today)
    if saved is not None:
        return saved

    subjects = list(db.scalars(select(Subject).where(Subject.user_id == user.id).order_by(Subject.name)))
    if not subjects:
        return None
    assignments = list(
        db.scalars(
            select(Assignment)
            .join(Subject, Assignment.subject_id == Subject.id)
            .where(Subject.user_id == user.id, Assignment.status == "pending")
            .order_by(Assignment.due_date)
            .limit(MAX_ASSIGNMENTS)
        )
    )
    names = [s.name for s in subjects] + [a.title for a in assignments]
    text = _checked(ask_ai_for(db, user, suggestion_prompt(subjects, assignments, today)), names)
    # If two tabs asked at once, the first answer is kept and both show it.
    insert_if_new(db, DailySuggestion, user_id=user.id, date=today, text=text)
    db.commit()
    return _saved(db, user, today)


def _saved(db: Session, user: User, today: date) -> str | None:
    return db.scalar(
        select(DailySuggestion.text).where(DailySuggestion.user_id == user.id, DailySuggestion.date == today)
    )


def _checked(reply: str, names: list[str]) -> str:
    """The reply on one line. It must be short and name something the student really has."""
    text = " ".join(reply.split()).strip('"')
    if not text or len(text) > MAX_LENGTH or not any(name.lower() in text.lower() for name in names):
        raise AIUnavailableError()
    return text
