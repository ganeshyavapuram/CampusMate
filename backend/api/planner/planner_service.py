"""Study planner business rules. Every query is limited to the signed-in student (ADR-011)."""
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.planner.planner_schemas import GenerateRequest, SessionOut
from core.exceptions import NotFoundError, RuleViolationError
from db.models import StudySession, Subject, User
from utils.dates import today_for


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
