"""Calls the dashboard service."""
from sqlalchemy.orm import Session

from api.dashboard import dashboard_service
from api.dashboard.dashboard_schemas import DashboardOut
from db.models import User


def get_dashboard(db: Session, user: User) -> DashboardOut:
    return dashboard_service.get_dashboard(db, user)
