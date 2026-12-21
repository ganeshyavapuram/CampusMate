"""Auth URLs."""
from fastapi import APIRouter, Depends

from api.auth.auth_dependency import get_current_user
from api.auth.auth_schemas import MeResponse
from db.models import User

auth_router = APIRouter(tags=["auth"])


@auth_router.get("/me", response_model=MeResponse)
def me(current_user: User = Depends(get_current_user)) -> MeResponse:
    """Returns the signed-in student; 401 without a valid token. Creates their records on first sign-in."""
    return MeResponse(uid=current_user.firebase_uid, name=current_user.name, email=current_user.email)
