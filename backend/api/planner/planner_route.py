"""Study planner URLs."""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.auth.auth_dependency import get_current_user
from api.planner import planner_controller
from api.planner.planner_schemas import GenerateRequest, MissedOut, SessionOut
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
    """Replaces the planned sessions from today on with a new AI plan and returns all sessions.

    503 if the AI is unavailable or its plan breaks a rule, 429 over the daily AI limit; the old
    plan is then unchanged.
    """
    return planner_controller.generate_plan(db, user, data)


@planner_router.post("/sessions/{session_id}/complete", response_model=SessionOut)
def complete_session(
    session_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> SessionOut:
    """Marks a session completed. Safe to repeat. 422 for a future session, 409 for a missed one."""
    return planner_controller.complete_session(db, user, session_id)


@planner_router.post("/sessions/{session_id}/missed", response_model=MissedOut)
def miss_session(
    session_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> MissedOut:
    """Marks a session missed and re-plans the rest.

    If only the re-plan fails, the answer is still 200 with "replanned": false and a message;
    send the request again to retry.
    """
    return planner_controller.miss_session(db, user, session_id)
