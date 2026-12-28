"""The four reports, worked out from the database on every request (ADR-029)."""
from datetime import date, datetime, timedelta

from sqlalchemy import and_, case, func, select
from sqlalchemy.orm import Session

from api.attendance import attendance_service
from api.reports.reports_schemas import AssignmentsRow, AttendanceRow, NotesRow, WeeklyReport, WeeklySubject
from db.models import Assignment, Note, QuizAttempt, StudySession, Subject, User
from db.ownership import get_owned_subject
from utils.dates import today_for

SUMMARY_LENGTH = 200


def _count_if(condition):
    return func.coalesce(func.sum(case((condition, 1), else_=0)), 0)


def weekly_report(db: Session, user: User, week_start: date | None, now: datetime | None = None) -> WeeklyReport:
    """The Monday-to-Sunday week that contains `week_start`; the current week if it is left out (US-039)."""
    day = week_start or today_for(user, now)
    monday = day - timedelta(days=day.weekday())
    sunday = monday + timedelta(days=6)

    done = StudySession.status == "completed"
    # The week is part of the join, so subjects without sessions that week still appear, with zeros.
    in_week = and_(StudySession.subject_id == Subject.id, StudySession.scheduled_date.between(monday, sunday))
    sessions = db.execute(
        select(
            Subject.name,
            func.coalesce(func.sum(case((done, StudySession.duration_minutes), else_=0)), 0),
            _count_if(done),
            func.count(StudySession.id),
        )
        .outerjoin(StudySession, in_week)
        .where(Subject.user_id == user.id)
        .group_by(Subject.id, Subject.name)
        .order_by(Subject.name)
    )
    due, completed = db.execute(
        select(func.count(Assignment.id), _count_if(Assignment.status == "completed"))
        .join(Subject, Assignment.subject_id == Subject.id)
        .where(Subject.user_id == user.id, Assignment.due_date.between(monday, sunday))
    ).one()
    return WeeklyReport(
        week_start=monday,
        week_end=sunday,
        subjects=[
            WeeklySubject(subject_name=name, minutes_completed=minutes, sessions_completed=n, sessions_planned=total)
            for name, minutes, n, total in sessions
        ],
        assignments_due=due,
        assignments_completed=completed,
        assignments_completed_percent=round(completed * 100 / due, 1) if due else None,
    )


def attendance_report(db: Session, user: User) -> list[AttendanceRow]:
    """The attendance screen's own figures, so the two always match (US-040)."""
    return [
        AttendanceRow(
            subject_name=s.subject_name,
            held=s.total,
            attended=s.attended,
            percentage=s.percentage,
            status={"none": "No classes logged yet", "ok": "OK", "at_risk": "At risk"}.get(s.status, f"Below {s.threshold}%"),
        )
        for s in attendance_service.summarize(db, user)
    ]


def assignments_report(
    db: Session, user: User, subject_id: str | None, now: datetime | None = None
) -> list[AssignmentsRow]:
    """Pending, completed and overdue counts per subject (US-041)."""
    pending = Assignment.status == "pending"
    query = (
        select(
            Subject.name,
            _count_if(pending),
            _count_if(Assignment.status == "completed"),
            _count_if(and_(pending, Assignment.due_date < today_for(user, now))),
        )
        .outerjoin(Assignment, Assignment.subject_id == Subject.id)
        .where(Subject.user_id == user.id)
        .group_by(Subject.id, Subject.name)
        .order_by(Subject.name)
    )
    return [
        AssignmentsRow(subject_name=name, pending=p, completed=c, overdue=o)
        for name, p, c, o in db.execute(_for_subject(db, user, query, subject_id))
    ]


def notes_report(db: Session, user: User, subject_id: str | None) -> list[NotesRow]:
    """Every note with the start of its summary and its best quiz score, newest first (US-042)."""
    best = (
        select(
            QuizAttempt.note_id, func.max(QuizAttempt.score).label("score"), func.max(QuizAttempt.total).label("total")
        )
        .group_by(QuizAttempt.note_id)
        .subquery()
    )
    query = (
        select(
            Subject.name,
            Note.title,
            Note.uploaded_at,
            func.substr(Note.ai_summary, 1, SUMMARY_LENGTH),
            best.c.score,
            best.c.total,
        )
        .join(Subject, Note.subject_id == Subject.id)
        .outerjoin(best, best.c.note_id == Note.id)
        .where(Subject.user_id == user.id)
        .order_by(Note.uploaded_at.desc(), Note.title)
    )
    return [
        NotesRow(
            subject_name=name, title=title, uploaded_at=uploaded, summary_start=start, best_score=score, best_total=total
        )
        for name, title, uploaded, start, score, total in db.execute(_for_subject(db, user, query, subject_id))
    ]


def _for_subject(db: Session, user: User, query, subject_id: str | None):
    if subject_id is None:
        return query
    return query.where(Subject.id == get_owned_subject(db, user, subject_id).id)
