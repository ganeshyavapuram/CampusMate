"""Subject business rules and queries. Every query is limited to the signed-in student (ADR-011)."""
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.subjects.subjects_schemas import SubjectCreate
from api.subjects.subjects_validation import exam_date_error, today_in
from core.exceptions import ConflictError, RuleViolationError
from db.models import Subject, User


def list_subjects(db: Session, user: User) -> list[Subject]:
    """The student's subjects, A to Z ignoring case."""
    query = select(Subject).where(Subject.user_id == user.id).order_by(func.lower(Subject.name), Subject.id)
    return list(db.scalars(query))


def create_subject(db: Session, user: User, data: SubjectCreate, now: datetime | None = None) -> Subject:
    error = exam_date_error(data.exam_date, today_in(user.time_zone, now or datetime.now(UTC)))
    if error:
        raise RuleViolationError(error)

    duplicate = db.scalar(
        select(Subject.id).where(Subject.user_id == user.id, func.lower(Subject.name) == func.lower(data.name))
    )
    if duplicate is not None:
        raise ConflictError(f'You already have a subject called "{data.name}".')

    subject = Subject(
        user_id=user.id,  # always from the verified token, never from the request (ADR-011)
        name=data.name,
        is_weak_subject=data.is_weak_subject,
        exam_date=data.exam_date,
    )
    db.add(subject)
    db.commit()
    return subject
