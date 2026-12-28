"""Assignment business rules and queries. Every query is limited to the signed-in student (ADR-011)."""
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.assignments.assignments_schemas import (
    AssignmentCompleted,
    AssignmentCreate,
    AssignmentOut,
    AssignmentStatus,
    AssignmentUpdate,
)
from api.assignments.assignments_validation import due_date_error
from api.gamification import gamification_service
from api.gamification.gamification_schemas import CompletionReward
from core.exceptions import ConflictError, RuleViolationError
from db.models import Assignment, Subject, User
from db.ownership import get_owned_child, get_owned_subject
from utils.dates import today_for, utc_now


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


def update_assignment(
    db: Session, user: User, assignment_id: str, data: AssignmentUpdate, now: datetime | None = None
) -> AssignmentOut:
    assignment = _get_assignment(db, user, assignment_id)
    if assignment.status == "completed":
        raise ConflictError("This assignment is completed. Reopen it before changing it.")
    changes = data.model_dump(include=data.model_fields_set)

    if "subject_id" in changes:
        get_owned_subject(db, user, changes["subject_id"])
    # Only a newly chosen date is checked, so an overdue assignment can still be edited (US-025).
    if "due_date" in changes and changes["due_date"] != assignment.due_date:
        _check_due_date(changes["due_date"], today_for(user, now))
    if "description" in changes:
        changes["description"] = changes["description"] or None

    for field, value in changes.items():
        setattr(assignment, field, value)
    db.commit()
    return _out(db, assignment)


def complete_assignment(
    db: Session, user: User, assignment_id: str, now: datetime | None = None
) -> AssignmentCompleted:
    """Marks it completed and gives the reward, both or neither. Repeating it changes nothing (US-026)."""
    reward = CompletionReward()
    assignment = _get_assignment(db, user, assignment_id)
    if assignment.status != "completed":
        assignment.status = "completed"
        assignment.completed_at = now or utc_now()
        reward = gamification_service.reward_completion(
            db, user, gamification_service.SOURCE_ASSIGNMENT, assignment.id, today_for(user, now)
        )
        db.commit()
    return AssignmentCompleted(**_out(db, assignment).model_dump(), reward=reward)


def delete_assignment(db: Session, user: User, assignment_id: str) -> None:
    db.delete(_get_assignment(db, user, assignment_id))
    db.commit()


def _get_assignment(db: Session, user: User, assignment_id: str) -> Assignment:
    return get_owned_child(db, user, Assignment, assignment_id, "Assignment")


def _out(db: Session, assignment: Assignment) -> AssignmentOut:
    return _to_out(assignment, db.get(Subject, assignment.subject_id).name)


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
