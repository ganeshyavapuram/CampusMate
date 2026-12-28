"""Auth URLs."""
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from api.auth import auth_controller
from api.auth.auth_dependency import get_current_user
from api.auth.auth_schemas import MeResponse, ProfileOut, ProfileUpdate
from db.database import get_db
from db.models import User

auth_router = APIRouter(tags=["auth"])


@auth_router.get("/me", response_model=MeResponse)
def me(current_user: User = Depends(get_current_user)) -> MeResponse:
    """Returns the signed-in student; 401 without a valid token. Creates their records on first sign-in."""
    return MeResponse(uid=current_user.firebase_uid, name=current_user.name, email=current_user.email)


@auth_router.get("/users/me", response_model=ProfileOut)
def get_profile(current_user: User = Depends(get_current_user)) -> User:
    """The student's name, email, daily study hours and time zone."""
    return current_user


@auth_router.patch("/users/me", response_model=ProfileOut)
def update_profile(
    data: ProfileUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> User:
    """Changes only the fields sent: name, daily study hours (0.5 to 12 in steps of 0.5) or time zone."""
    return auth_controller.update_profile(db, current_user, data)


@auth_router.delete("/users/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Response:
    """Permanently deletes the student and everything that belongs to them. There is no undo."""
    auth_controller.delete_account(db, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
