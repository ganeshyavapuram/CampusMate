"""Calls the assignment service and turns its errors into HTTP responses."""
from sqlalchemy.orm import Session

from api.assignments import assignments_service
from api.assignments.assignments_schemas import (
    AssignmentCompleted,
    AssignmentCreate,
    AssignmentOut,
    AssignmentStatus,
    AssignmentUpdate,
)
from core import http_errors
from db.models import User


def list_assignments(db: Session, user: User, status: AssignmentStatus | None) -> list[AssignmentOut]:
    return assignments_service.list_assignments(db, user, status)


def create_assignment(db: Session, user: User, data: AssignmentCreate) -> AssignmentOut:
    return http_errors.run(lambda: assignments_service.create_assignment(db, user, data))


def update_assignment(db: Session, user: User, assignment_id: str, data: AssignmentUpdate) -> AssignmentOut:
    return http_errors.run(lambda: assignments_service.update_assignment(db, user, assignment_id, data))


def complete_assignment(db: Session, user: User, assignment_id: str) -> AssignmentCompleted:
    return http_errors.run(lambda: assignments_service.complete_assignment(db, user, assignment_id))


def reopen_assignment(db: Session, user: User, assignment_id: str) -> AssignmentOut:
    return http_errors.run(lambda: assignments_service.reopen_assignment(db, user, assignment_id))


def delete_assignment(db: Session, user: User, assignment_id: str) -> None:
    http_errors.run(lambda: assignments_service.delete_assignment(db, user, assignment_id))
