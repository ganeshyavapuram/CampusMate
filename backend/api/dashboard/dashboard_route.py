"""Dashboard URLs."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.auth.auth_dependency import get_current_user
from api.dashboard import dashboard_controller
from api.dashboard.dashboard_schemas import DashboardOut, SuggestionOut
from db.database import get_db
from db.models import User

dashboard_router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@dashboard_router.get("", response_model=DashboardOut)
def get_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> DashboardOut:
    """Everything the dashboard shows. Sections with no data are empty lists."""
    return dashboard_controller.get_dashboard(db, user)


@dashboard_router.get("/suggestion", response_model=SuggestionOut)
def get_suggestion(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> SuggestionOut:
    """Today's AI study suggestion, asked for once a day. 503 or 429 if the AI can't answer; ask again later."""
    return dashboard_controller.get_suggestion(db, user)
