"""get_current_user: the one dependency every protected route uses (ADR-004, ADR-011)."""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth

from api.auth.auth_schemas import FirebaseUser
from core.security import InvalidTokenError, verify_firebase_token

# auto_error=False so a missing header gets the same 401 as a bad token, not FastAPI's default 403.
_bearer = HTTPBearer(auto_error=False)

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Not signed in.",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> FirebaseUser:
    """Returns the verified caller, or raises 401 if the bearer token is missing or invalid."""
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
