"""Calls the assignment service and turns its errors into HTTP responses."""
from sqlalchemy.orm import Session

from api.assignments import assignments_service
from api.assignments.assignments_schemas import AssignmentCreate, AssignmentOut, AssignmentStatus
from core import http_errors
from db.models import User


def list_assignments(db: Session, user: User, status: AssignmentStatus | None) -> list[AssignmentOut]:
    return assignments_service.list_assignments(db, user, status)


def create_assignment(db: Session, user: User, data: AssignmentCreate) -> AssignmentOut:
    return http_errors.run(lambda: assignments_service.create_assignment(db, user, data))
