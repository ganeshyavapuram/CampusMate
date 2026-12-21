"""Subject business rules and queries. Every query is limited to the signed-in student (ADR-011)."""
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.subjects.subjects_schemas import SubjectCreate, SubjectDeletePreview, SubjectUpdate
from api.subjects.subjects_validation import exam_date_error, today_in
from core.exceptions import ConflictError, NotFoundError, RuleViolationError
from db.models import Assignment, Attendance, Note, StudySession, Subject, User


def list_subjects(db: Session, user: User) -> list[Subject]:
    """The student's subjects, A to Z ignoring case."""
    query = select(Subject).where(Subject.user_id == user.id).order_by(func.lower(Subject.name), Subject.id)
    return list(db.scalars(query))


def get_subject(db: Session, user: User, subject_id: str) -> Subject:
    """The student's own subject. Someone else's id is treated as missing, so it reveals nothing (ADR-011)."""
    subject = db.scalar(select(Subject).where(Subject.id == subject_id, Subject.user_id == user.id))
    if subject is None:
        raise NotFoundError("Subject not found.")
    return subject


def create_subject(db: Session, user: User, data: SubjectCreate, now: datetime | None = None) -> Subject:
    _check_exam_date(user, data.exam_date, now)
    _check_name_is_free(db, user, data.name)

    subject = Subject(
        user_id=user.id,  # always from the verified token, never from the request (ADR-011)
        name=data.name,
        is_weak_subject=data.is_weak_subject,
        exam_date=data.exam_date,
    )
    db.add(subject)
    db.commit()
    return subject


def update_subject(
    db: Session, user: User, subject_id: str, data: SubjectUpdate, now: datetime | None = None
) -> Subject:
    subject = get_subject(db, user, subject_id)
    changes = data.model_dump(include=data.model_fields_set)

    # Only a newly chosen date is checked, so a subject whose exam has passed can still be renamed.
    if "exam_date" in changes and changes["exam_date"] != subject.exam_date:
        _check_exam_date(user, changes["exam_date"], now)
    if "name" in changes:
        _check_name_is_free(db, user, changes["name"], ignore_id=subject.id)

    for field, value in changes.items():
        setattr(subject, field, value)
    db.commit()
    return subject


def delete_preview(db: Session, user: User, subject_id: str) -> SubjectDeletePreview:
    subject = get_subject(db, user, subject_id)

    def count(model) -> int:
        return db.scalar(select(func.count()).select_from(model).where(model.subject_id == subject.id))

    return SubjectDeletePreview(
        assignments=count(Assignment),
        notes=count(Note),
        study_sessions=count(StudySession),
        attendance_records=count(Attendance),
    )


def delete_subject(db: Session, user: User, subject_id: str) -> None:
    """Deletes the subject; the database's ON DELETE CASCADE removes its records (ADR-023)."""
    subject = get_subject(db, user, subject_id)
    db.delete(subject)
    db.commit()


def _check_exam_date(user: User, exam_date, now: datetime | None) -> None:
    error = exam_date_error(exam_date, today_in(user.time_zone, now or datetime.now(UTC)))
    if error:
        raise RuleViolationError(error)


def _check_name_is_free(db: Session, user: User, name: str, ignore_id: str | None = None) -> None:
    """Names are unique per student, ignoring case (US-005). A subject may change the case of its own name."""
    query = select(Subject.id).where(Subject.user_id == user.id, func.lower(Subject.name) == func.lower(name))
    if ignore_id is not None:
        query = query.where(Subject.id != ignore_id)
    if db.scalar(query) is not None:
        raise ConflictError(f'You already have a subject called "{name}".')
