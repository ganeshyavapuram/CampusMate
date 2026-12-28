"""Study planner business rules. Every query is limited to the signed-in student (ADR-011)."""
import logging
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.planner.planner_prompts import timetable_prompt
from api.planner.planner_schemas import GenerateRequest, PlannedSession, SessionOut
from api.planner.planner_validation import PlanSubject, timetable_error
from core.exceptions import AIUnavailableError, NotFoundError, RuleViolationError
from db.models import StudySession, Subject, User
from utils.ai_json import parse_reply
from utils.ai_quota import ask_ai_for
from utils.dates import today_for

logger = logging.getLogger(__name__)

BAD_PLAN = "The AI service is unavailable: it couldn't make a valid plan. Nothing was changed. Please try again later."


def list_sessions(
    db: Session, user: User, start: date | None = None, end: date | None = None, now: datetime | None = None
) -> list[SessionOut]:
    """The student's sessions by date, optionally only those from `start` to `end`, both included."""
    query = (
        select(StudySession, Subject.name)
        .join(Subject, StudySession.subject_id == Subject.id)
        .where(Subject.user_id == user.id)
        .order_by(StudySession.scheduled_date, Subject.name, StudySession.id)
    )
    if start is not None:
        query = query.where(StudySession.scheduled_date >= start)
    if end is not None:
        query = query.where(StudySession.scheduled_date <= end)
    today = today_for(user, now)
    return [_to_out(session, name, today) for session, name in db.execute(query)]


def generate_plan(db: Session, user: User, data: GenerateRequest, now: datetime | None = None) -> list[SessionOut]:
    today = today_for(user, now)
    subjects = _chosen_subjects(db, user, data.subject_ids, today)
    db.add_all(_sample_timetable(subjects, today))
    db.commit()
    return list_sessions(db, user, now=now)


def generate_timetable(
    db: Session,
    user: User,
    subjects: list[PlanSubject],
    daily_hours: float,
    today: date,
    last_day: date,
    must_include: set[str] = frozenset(),
) -> list[PlannedSession]:
    """Asks the AI for a timetable. It is not checked against the rules yet, only for its shape."""
    prompt = timetable_prompt(subjects, int(daily_hours * 60), today, last_day, must_include)
    return parse_reply(ask_ai_for(db, user, prompt), list[PlannedSession], BAD_PLAN)


def save_timetable(
    db: Session,
    planned: list[PlannedSession],
    subjects: list[PlanSubject],
    daily_hours: float,
    today: date,
    last_day: date,
    must_include: set[str] = frozenset(),
) -> None:
    """Adds the sessions if the plan follows every rule, otherwise raises and adds none. The caller commits."""
    error = timetable_error(planned, subjects, daily_hours, today, last_day, must_include)
    if error:
        logger.warning("AI timetable rejected: %s", error)
        raise AIUnavailableError(BAD_PLAN)
    db.add_all(
        StudySession(
            subject_id=p.subject_id, scheduled_date=p.date, duration_minutes=p.duration_minutes, status="planned"
        )
        for p in planned
    )


def _sample_timetable(subjects: list[Subject], today: date) -> list[StudySession]:
    """A stand-in for the AI: one hour per subject on each of the next three days."""
    return [
        StudySession(subject_id=subject.id, scheduled_date=today + timedelta(days=offset), duration_minutes=60)
        for subject in subjects
        for offset in range(1, 4)
    ]


def _chosen_subjects(db: Session, user: User, subject_ids: list[str], today: date) -> list[Subject]:
    query = select(Subject).where(Subject.user_id == user.id, Subject.id.in_(subject_ids)).order_by(Subject.name)
    subjects = list(db.scalars(query))
    if len(subjects) != len(set(subject_ids)):
        raise NotFoundError("Subject not found.")
    for subject in subjects:
        if subject.exam_date is not None and subject.exam_date < today:
            raise RuleViolationError(f"The exam date for {subject.name} has passed. Update it or leave it out.")
    return subjects


def _to_out(session: StudySession, subject_name: str, today: date) -> SessionOut:
    return SessionOut(
        id=session.id,
        subject_id=session.subject_id,
        subject_name=subject_name,
        scheduled_date=session.scheduled_date,
        duration_minutes=session.duration_minutes,
        status=session.status,
        not_marked=session.status == "planned" and session.scheduled_date < today,
    )
