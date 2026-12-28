"""Combines the other features' data for the dashboard. It reads only; each rule stays in its own feature."""
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.assignments import assignments_service
from api.attendance import attendance_service
from api.dashboard.dashboard_schemas import DashboardOut, RewardsBrief, SessionBrief, UpcomingExam
from api.gamification import gamification_service
from api.subjects import timetable_service
from db.models import StudySession, Subject, User
from utils.dates import today_for


def get_dashboard(db: Session, user: User, now: datetime | None = None) -> DashboardOut:
    today = today_for(user, now)
    return DashboardOut(
        name=user.name,
        today=today,
        todays_classes=timetable_service.todays_slots(db, user, now),
        todays_sessions=_todays_sessions(db, user, today),
        pending_assignments=assignments_service.list_assignments(db, user, "pending"),
        upcoming_exams=_upcoming_exams(db, user, today),
        attendance=attendance_service.summarize(db, user),
        rewards=RewardsBrief(**gamification_service.get_rewards(db, user, now).model_dump(exclude={"badges"})),
    )


def _todays_sessions(db: Session, user: User, today: date) -> list[SessionBrief]:
    query = (
        select(StudySession, Subject.name)
        .join(Subject, StudySession.subject_id == Subject.id)
        .where(Subject.user_id == user.id, StudySession.scheduled_date == today, StudySession.status == "planned")
        .order_by(Subject.name, StudySession.id)
    )
    return [
        SessionBrief(
            id=s.id,
            subject_id=s.subject_id,
            subject_name=name,
            scheduled_date=s.scheduled_date,
            duration_minutes=s.duration_minutes,
        )
        for s, name in db.execute(query)
    ]


def _upcoming_exams(db: Session, user: User, today: date) -> list[UpcomingExam]:
    """Exams today or later, nearest first."""
    query = (
        select(Subject)
        .where(Subject.user_id == user.id, Subject.exam_date >= today)
        .order_by(Subject.exam_date, Subject.name)
    )
    return [
        UpcomingExam(subject_id=s.id, subject_name=s.name, exam_date=s.exam_date, days_left=(s.exam_date - today).days)
        for s in db.scalars(query)
    ]
