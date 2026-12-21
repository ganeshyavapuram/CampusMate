"""Verifies Firebase ID tokens with the Firebase Admin SDK (ADR-004)."""
from functools import lru_cache

import firebase_admin
from firebase_admin import auth, credentials
from google.auth.credentials import AnonymousCredentials

from core.config import get_settings


class InvalidTokenError(Exception):
    """The token is missing, malformed, expired, revoked or for another Firebase project."""


class _NoCredentials(credentials.Base):
    # Checking an ID token only reads Google's public signing keys, so no service account is needed.
    def get_credential(self) -> AnonymousCredentials:
        return AnonymousCredentials()


@lru_cache
def _firebase_app() -> firebase_admin.App:
    settings = get_settings()
    credential = (
        credentials.Certificate(settings.firebase_credentials_path)
        if settings.firebase_credentials_path
        else _NoCredentials()
    )
    return firebase_admin.initialize_app(credential, {"projectId": settings.firebase_project_id})


def verify_firebase_token(id_token: str) -> dict:
    """Returns the token's claims (uid, email, name, ...) or raises InvalidTokenError.

    firebase_admin's CertificateFetchError (Google's keys unreachable) is left to propagate:
    that is an outage, not a bad token.
    """
    try:
        return auth.verify_id_token(id_token, app=_firebase_app())
    except (ValueError, auth.InvalidIdTokenError) as err:
        # InvalidIdTokenError also covers expired and revoked tokens.
        raise InvalidTokenError(str(err)) from err
