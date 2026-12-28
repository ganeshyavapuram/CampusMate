"""Reward URLs."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.auth.auth_dependency import get_current_user
from api.gamification import gamification_controller
from api.gamification.gamification_schemas import RewardsOut
from db.database import get_db
from db.models import User

gamification_router = APIRouter(prefix="/rewards", tags=["rewards"])


@gamification_router.get("", response_model=RewardsOut)
def get_rewards(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> RewardsOut:
    """The student's XP, level, streak and badges, including the ones still to earn."""
    return gamification_controller.get_rewards(db, user)
