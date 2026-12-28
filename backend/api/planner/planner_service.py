"""Study planner business rules. Every query is limited to the signed-in student (ADR-011)."""
import logging
from datetime import date, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from api.gamification import gamification_service
from api.gamification.gamification_schemas import CompletionReward
from api.planner.planner_prompts import timetable_prompt
from api.planner.planner_schemas import GenerateRequest, MissedOut, PlannedSession, SessionCompleted, SessionOut
from api.planner.planner_validation import PlanSubject, timetable_error
from core.exceptions import (
    AILimitReachedError,
    AIUnavailableError,
    ConflictError,
    NotFoundError,
    RuleViolationError,
)
from db.models import StudySession, Subject, User
from db.ownership import get_owned_child
from utils.ai_json import parse_reply
from utils.ai_quota import ask_ai_for
from utils.dates import today_for

logger = logging.getLogger(__name__)

# How far to plan when none of the subjects has an exam date.
DAYS_WITHOUT_EXAMS = timedelta(days=13)

# Used for a re-plan only if the student has never saved their study hours.
DEFAULT_DAILY_HOURS = 2.0

REPLAN_FAILED = "The session is marked missed, but the AI couldn't make a new plan. Your other sessions are unchanged."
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
    """Makes a new plan for the chosen subjects and saves the study hours for next time (US-010, US-011)."""
    today = today_for(user, now)
    _check_chosen_subjects(db, user, data.subject_ids, today)
    _replace_plan(db, user, set(data.subject_ids), data.daily_hours, today)
    return list_sessions(db, user, now=now)


def complete_session(db: Session, user: User, session_id: str, now: datetime | None = None) -> SessionCompleted:
    """Marks a session dated today or earlier completed and gives the reward, both or neither (US-013)."""
    reward = CompletionReward()
    today = today_for(user, now)
    session = _get_session(db, user, session_id)
    if session.status == "missed":
        raise ConflictError("This session was already marked missed.")
    if session.status == "planned":
        _check_has_started(session, today)
        session.status = "completed"
        reward = gamification_service.reward_completion(
            db, user, gamification_service.SOURCE_SESSION, session.id, today
        )
        db.commit()
    return SessionCompleted(**_out(db, session, today).model_dump(), reward=reward)


def miss_session(db: Session, user: User, session_id: str, now: datetime | None = None) -> MissedOut:
    """Marks a session missed, then re-plans the remaining work (US-014).

    The mark is saved first, so a failed re-plan doesn't lose it. Calling this again for a missed
    session tries the re-plan again.
    """
    today = today_for(user, now)
    session = _get_session(db, user, session_id)
    if session.status == "completed":
        raise ConflictError("This session was already marked completed.")
    if session.status == "planned":
        _check_has_started(session, today)
        session.status = "missed"
        db.commit()
    try:
        _replan_remaining(db, user, session.subject_id, today)
    except (AIUnavailableError, AILimitReachedError) as error:
        db.rollback()
        reason = error.message if isinstance(error, AILimitReachedError) else REPLAN_FAILED
        return MissedOut(session=_out(db, session, today), replanned=False, message=reason)
    return MissedOut(session=_out(db, session, today), replanned=True, message=None)


def count_replaceable(db: Session, user: User, now: datetime | None = None) -> int:
    """How many sessions regenerating would replace (US-015)."""
    return len(_planned_from(db, user, today_for(user, now)))


def regenerate_plan(db: Session, user: User, now: datetime | None = None) -> list[SessionOut]:
    """A new plan from the current subjects, exam dates, weak flags and saved hours (US-015)."""
    today = today_for(user, now)
    if user.daily_study_hours is None:
        raise RuleViolationError("Choose your study hours per day first.")
    query = select(Subject.id).where(
        Subject.user_id == user.id, or_(Subject.exam_date.is_(None), Subject.exam_date >= today)
    )
    subject_ids = set(db.scalars(query))
    if not subject_ids:
        raise RuleViolationError("Add a subject with an upcoming exam first.")
    _replace_plan(db, user, subject_ids, user.daily_study_hours, today)
    return list_sessions(db, user, now=now)


def list_unmarked(db: Session, user: User, now: datetime | None = None) -> list[SessionOut]:
    """Planned sessions from past days. Their status is never changed automatically (US-013)."""
    yesterday = today_for(user, now) - timedelta(days=1)
    return [s for s in list_sessions(db, user, end=yesterday, now=now) if s.not_marked]


def _replan_remaining(db: Session, user: User, missed_subject_id: str, today: date) -> None:
    remaining = _planned_from(db, user, today)
    ids = {s.subject_id for s in remaining} | {missed_subject_id}
    still_useful = {s.id for s in _plan_subjects(db, user, ids) if s.exam_date is None or s.exam_date >= today}
    if still_useful:
        hours = user.daily_study_hours or DEFAULT_DAILY_HOURS
        _replace_plan(db, user, still_useful, hours, today, must_include=still_useful)


def _replace_plan(
    db: Session, user: User, subject_ids: set[str], daily_hours: float, today: date, must_include: set[str] = frozenset()
) -> None:
    """Asks the AI for a plan and swaps it for the planned sessions from today on.

    Everything is saved in one transaction after the AI's answer has passed every rule, so any
    failure leaves the old plan as it was (ADR-010, ADR-018). Completed and missed sessions, and
    past sessions the student hasn't marked yet, are never touched.
    """
    subjects = _plan_subjects(db, user, subject_ids)
    last_day = max((s.exam_date for s in subjects if s.exam_date), default=today + DAYS_WITHOUT_EXAMS)
    planned = generate_timetable(db, user, subjects, daily_hours, today, last_day, must_include)

    # Read again: the student may have changed a subject while the AI was answering.
    subjects = _plan_subjects(db, user, subject_ids)
    old_plan = _planned_from(db, user, today)
    save_timetable(db, planned, subjects, daily_hours, today, last_day, must_include)
    for session in old_plan:
        db.delete(session)
    user.daily_study_hours = daily_hours
    db.commit()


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


def _get_session(db: Session, user: User, session_id: str) -> StudySession:
    return get_owned_child(db, user, StudySession, session_id, "Study session")


def _check_has_started(session: StudySession, today: date) -> None:
    if session.scheduled_date > today:
        raise RuleViolationError("This session is in the future, so it can't be marked yet.")


def _planned_from(db: Session, user: User, today: date) -> list[StudySession]:
    """The planned sessions a new plan replaces."""
    query = (
        select(StudySession)
        .join(Subject, StudySession.subject_id == Subject.id)
        .where(Subject.user_id == user.id, StudySession.status == "planned", StudySession.scheduled_date >= today)
    )
    return list(db.scalars(query))


def _plan_subjects(db: Session, user: User, subject_ids: set[str]) -> list[PlanSubject]:
    query = select(Subject).where(Subject.user_id == user.id, Subject.id.in_(subject_ids)).order_by(Subject.name)
    return [PlanSubject(s.id, s.name, s.is_weak_subject, s.exam_date) for s in db.scalars(query)]


def _check_chosen_subjects(db: Session, user: User, subject_ids: list[str], today: date) -> None:
    query = select(Subject).where(Subject.user_id == user.id, Subject.id.in_(subject_ids)).order_by(Subject.name)
    subjects = list(db.scalars(query))
    if len(subjects) != len(set(subject_ids)):
        raise NotFoundError("Subject not found.")
    for subject in subjects:
        if subject.exam_date is not None and subject.exam_date < today:
            raise RuleViolationError(f"The exam date for {subject.name} has passed. Update it or leave it out.")


def _out(db: Session, session: StudySession, today: date) -> SessionOut:
    return _to_out(session, db.get(Subject, session.subject_id).name, today)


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
