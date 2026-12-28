"""Auth business logic: the student's own records (US-001)."""
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api.auth.auth_schemas import FirebaseUser, ProfileUpdate
from db.models import GamificationRecord, User
from utils.file_storage import delete_user_files

_NAME_MAX = 100  # users.name column length


class MissingEmailError(Exception):
    """The Google account behind the token has no email address."""


def _display_name(firebase_user: FirebaseUser, email: str) -> str:
    name = (firebase_user.name or "").strip() or email.split("@")[0]
    return name[:_NAME_MAX]


def get_or_create_user(db: Session, firebase_user: FirebaseUser) -> User:
    """Returns the student's User row, creating it and their GamificationRecord on first sign-in."""
    user = db.scalar(select(User).where(User.firebase_uid == firebase_user.uid))
    if user is not None:
        return user

    if not firebase_user.email:
        raise MissingEmailError(firebase_user.uid)

    user = User(
        firebase_uid=firebase_user.uid,
        name=_display_name(firebase_user, firebase_user.email),
        email=firebase_user.email,
    )
    db.add(user)
    try:
        db.flush()  # assigns user.id
        db.add(GamificationRecord(user_id=user.id))
        db.commit()
    except IntegrityError:
        # Another request created this student at the same moment; use the row it made.
        db.rollback()
        user = db.scalar(select(User).where(User.firebase_uid == firebase_user.uid))
        if user is None:
            raise
    return user


def update_profile(db: Session, user: User, data: ProfileUpdate) -> User:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    return user


def delete_account(db: Session, user: User) -> None:
    """Deletes the student; ON DELETE CASCADE removes everything that belongs to them (ADR-023)."""
    user_id = user.id
    db.delete(user)
    db.commit()
    delete_user_files(user_id)  # the database can't cascade to the disk
