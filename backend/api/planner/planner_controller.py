"""Calls the planner service and turns its errors into HTTP responses."""
from datetime import date

from sqlalchemy.orm import Session

from api.planner import planner_service
from api.planner.planner_schemas import GenerateRequest, MissedOut, RegeneratePreview, SessionCompleted, SessionOut
from core import http_errors
from db.models import User


def list_sessions(db: Session, user: User, start: date | None, end: date | None) -> list[SessionOut]:
    return planner_service.list_sessions(db, user, start, end)


def generate_plan(db: Session, user: User, data: GenerateRequest) -> list[SessionOut]:
    return http_errors.run(lambda: planner_service.generate_plan(db, user, data))


def complete_session(db: Session, user: User, session_id: str) -> SessionCompleted:
    return http_errors.run(lambda: planner_service.complete_session(db, user, session_id))


def miss_session(db: Session, user: User, session_id: str) -> MissedOut:
    return http_errors.run(lambda: planner_service.miss_session(db, user, session_id))


def preview_regenerate(db: Session, user: User) -> RegeneratePreview:
    return RegeneratePreview(sessions_to_replace=planner_service.count_replaceable(db, user))


def regenerate_plan(db: Session, user: User) -> list[SessionOut]:
    return http_errors.run(lambda: planner_service.regenerate_plan(db, user))


def list_unmarked(db: Session, user: User) -> list[SessionOut]:
    return planner_service.list_unmarked(db, user)
