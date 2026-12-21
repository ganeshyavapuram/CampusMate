"""Request and response models for the auth feature."""
from pydantic import BaseModel


class FirebaseUser(BaseModel):
    """The caller, as proved by a verified Firebase ID token."""

    uid: str
    email: str | None = None
    name: str | None = None


class MeResponse(BaseModel):
    uid: str
    name: str
    email: str
