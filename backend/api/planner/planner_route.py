"""Study planner URLs."""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.auth.auth_dependency import get_current_user
from api.planner import planner_controller
from api.planner.planner_schemas import GenerateRequest, SessionOut
from db.database import get_db
from db.models import User

planner_router = APIRouter(prefix="/planner", tags=["planner"])


@planner_router.get("/sessions", response_model=list[SessionOut])
def list_sessions(
    start: date | None = None,
    end: date | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SessionOut]:
    """The student's study sessions by date. Add ?start= and ?end= for one week."""
    return planner_controller.list_sessions(db, user, start, end)


@planner_router.post("/generate", response_model=list[SessionOut])
def generate_plan(
    data: GenerateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[SessionOut]:
    """Makes a study plan for the chosen subjects and returns all sessions."""
    return planner_controller.generate_plan(db, user, data)
