"""Calls the gamification service."""
from sqlalchemy.orm import Session

from api.gamification import gamification_service
from api.gamification.gamification_schemas import RewardsOut
from db.models import User


def get_rewards(db: Session, user: User) -> RewardsOut:
    return gamification_service.get_rewards(db, user)
