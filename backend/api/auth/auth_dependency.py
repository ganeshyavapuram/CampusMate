"""get_current_user: the one dependency every protected route uses (ADR-004, ADR-011)."""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth
from sqlalchemy.orm import Session

from api.auth.auth_schemas import FirebaseUser
from api.auth.auth_service import MissingEmailError, get_or_create_user
from core.security import InvalidTokenError, verify_firebase_token
from db.database import get_db
from db.models import User

# auto_error=False so a missing header gets the same 401 as a bad token, not FastAPI's default 403.
_bearer = HTTPBearer(auto_error=False)

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Not signed in.",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_firebase_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> FirebaseUser:
    """Returns the caller proved by the bearer token, or raises 401 if it is missing or invalid."""
    if credentials is None:
        raise _UNAUTHORIZED
    try:
        claims = verify_firebase_token(credentials.credentials)
    except InvalidTokenError:
        raise _UNAUTHORIZED from None
    except auth.CertificateFetchError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Sign-in can't be checked right now. Please try again shortly.",
        ) from None
    return FirebaseUser(uid=claims["uid"], email=claims.get("email"), name=claims.get("name"))


def get_current_user(
    firebase_user: FirebaseUser = Depends(get_firebase_user),
    db: Session = Depends(get_db),
) -> User:
    """Returns the signed-in student's User row, creating it on their first sign-in."""
    try:
        return get_or_create_user(db, firebase_user)
    except MissingEmailError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This Google account has no email address, so it can't be used with CampusMate.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
