"""Auth URLs."""
from fastapi import APIRouter, Depends

from api.auth.auth_dependency import get_current_user
from api.auth.auth_schemas import FirebaseUser, MeResponse

auth_router = APIRouter(tags=["auth"])


@auth_router.get("/me", response_model=MeResponse)
def me(current_user: FirebaseUser = Depends(get_current_user)) -> MeResponse:
    """Returns the signed-in student's Firebase uid; 401 without a valid token."""
    return MeResponse(uid=current_user.uid)
