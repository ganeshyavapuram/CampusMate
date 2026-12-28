"""Turns the errors services raise into HTTP responses. Used by every feature's controller (ADR-030)."""
from collections.abc import Callable
from typing import TypeVar

from fastapi import HTTPException, status

from core.exceptions import (
    AILimitReachedError,
    AIUnavailableError,
    AppError,
    ConflictError,
    NotFoundError,
    RuleViolationError,
)

T = TypeVar("T")

_STATUS: dict[type[AppError], int] = {
    NotFoundError: status.HTTP_404_NOT_FOUND,
    ConflictError: status.HTTP_409_CONFLICT,
    RuleViolationError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    AILimitReachedError: status.HTTP_429_TOO_MANY_REQUESTS,
    AIUnavailableError: status.HTTP_503_SERVICE_UNAVAILABLE,
}


def run(action: Callable[[], T]) -> T:
    """Calls the service; an AppError becomes its HTTP status with the student-friendly message as detail."""
    try:
        return action()
    except AppError as error:
        raise HTTPException(_STATUS[type(error)], detail=error.message) from None
