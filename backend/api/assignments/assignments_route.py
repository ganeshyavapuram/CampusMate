"""Assignment URLs."""
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from api.assignments import assignments_controller
from api.assignments.assignments_schemas import (
    AssignmentCompleted,
    AssignmentCreate,
    AssignmentOut,
    AssignmentStatus,
    AssignmentUpdate,
)
from api.auth.auth_dependency import get_current_user
from db.database import get_db
from db.models import User

assignments_router = APIRouter(prefix="/assignments", tags=["assignments"])


@assignments_router.get("", response_model=list[AssignmentOut])
def list_assignments(
    status: AssignmentStatus | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AssignmentOut]:
    """The student's assignments, nearest due date first. Add ?status=pending or ?status=completed to filter."""
    return assignments_controller.list_assignments(db, user, status)


@assignments_router.post("", response_model=AssignmentOut, status_code=status.HTTP_201_CREATED)
def create_assignment(
    data: AssignmentCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> AssignmentOut:
    """Adds a pending assignment. 404 if the subject isn't the student's; 422 for a past due date."""
    return assignments_controller.create_assignment(db, user, data)


@assignments_router.patch("/{assignment_id}", response_model=AssignmentOut)
def update_assignment(
    assignment_id: str,
    data: AssignmentUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssignmentOut:
    """Changes only the fields sent. 409 if it is completed; 422 for a newly chosen past due date."""
    return assignments_controller.update_assignment(db, user, assignment_id, data)


@assignments_router.post("/{assignment_id}/complete", response_model=AssignmentCompleted)
def complete_assignment(
    assignment_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> AssignmentCompleted:
    """Marks it completed. Safe to repeat: a completed assignment stays as it is."""
    return assignments_controller.complete_assignment(db, user, assignment_id)


@assignments_router.post("/{assignment_id}/reopen", response_model=AssignmentOut)
def reopen_assignment(
    assignment_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> AssignmentOut:
    """Puts it back on the pending list. Safe to repeat; it never changes XP."""
    return assignments_controller.reopen_assignment(db, user, assignment_id)


@assignments_router.delete("/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_assignment(
    assignment_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Response:
    assignments_controller.delete_assignment(db, user, assignment_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
