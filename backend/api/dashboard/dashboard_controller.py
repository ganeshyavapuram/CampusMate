"""Calls the dashboard service."""
from sqlalchemy.orm import Session

from api.dashboard import dashboard_service, suggestion_service
from api.dashboard.dashboard_schemas import DashboardOut, SuggestionOut
from core import http_errors
from db.models import User


def get_dashboard(db: Session, user: User) -> DashboardOut:
    return dashboard_service.get_dashboard(db, user)


def get_suggestion(db: Session, user: User) -> SuggestionOut:
    return SuggestionOut(text=http_errors.run(lambda: suggestion_service.get_suggestion(db, user)))
