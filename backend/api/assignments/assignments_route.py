"""Assignment URLs."""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from api.assignments import assignments_controller
from api.assignments.assignments_schemas import AssignmentCreate, AssignmentOut, AssignmentStatus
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
