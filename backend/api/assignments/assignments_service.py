"""Assignment business rules and queries. Every query is limited to the signed-in student (ADR-011)."""
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.assignments.assignments_schemas import AssignmentCreate, AssignmentOut, AssignmentStatus
from api.assignments.assignments_validation import due_date_error
from core.exceptions import RuleViolationError
from db.models import Assignment, Subject, User
from db.ownership import get_owned_subject
from utils.dates import today_for


def list_assignments(db: Session, user: User, status: AssignmentStatus | None = None) -> list[AssignmentOut]:
    """The student's assignments, nearest due date first."""
    query = (
        select(Assignment, Subject.name)
        .join(Subject, Assignment.subject_id == Subject.id)
        .where(Subject.user_id == user.id)
        .order_by(Assignment.due_date, Assignment.title, Assignment.id)
    )
    if status is not None:
        query = query.where(Assignment.status == status)
    return [_to_out(assignment, subject_name) for assignment, subject_name in db.execute(query)]


def create_assignment(
    db: Session, user: User, data: AssignmentCreate, now: datetime | None = None
) -> AssignmentOut:
    subject = get_owned_subject(db, user, data.subject_id)
    _check_due_date(data.due_date, today_for(user, now))
    assignment = Assignment(
        subject_id=subject.id,
        title=data.title,
        description=data.description or None,
        due_date=data.due_date,
        status="pending",
    )
    db.add(assignment)
    db.commit()
    return _to_out(assignment, subject.name)


def _to_out(assignment: Assignment, subject_name: str) -> AssignmentOut:
    return AssignmentOut(
        id=assignment.id,
        subject_id=assignment.subject_id,
        subject_name=subject_name,
        title=assignment.title,
        description=assignment.description,
        due_date=assignment.due_date,
        status=assignment.status,
        completed_at=assignment.completed_at,
    )


def _check_due_date(due_date: date, today: date) -> None:
    error = due_date_error(due_date, today)
    if error:
        raise RuleViolationError(error)
