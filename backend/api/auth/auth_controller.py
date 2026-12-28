"""Calls the auth service for the signed-in student's own profile."""
from sqlalchemy.orm import Session

from api.auth import auth_service
from api.auth.auth_schemas import ProfileUpdate
from db.models import User


def update_profile(db: Session, user: User, data: ProfileUpdate) -> User:
    return auth_service.update_profile(db, user, data)


def delete_account(db: Session, user: User) -> None:
    auth_service.delete_account(db, user)
