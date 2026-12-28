"""Errors services raise; each feature's controller turns them into HTTP responses (ADR-030).

The message is written for the student and is sent back as the response's "detail".
"""


class AppError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(AppError):
    """The record does not exist, or belongs to another student (ADR-011). Becomes 404."""


class ConflictError(AppError):
    """The change clashes with data the student already has, such as a duplicate name. Becomes 409."""


class RuleViolationError(AppError):
    """Well-formed input that breaks a business rule, such as an exam date in the past. Becomes 422."""


class AIUnavailableError(AppError):
    """The AI service failed, timed out or answered with something unusable. Becomes 503 (US-016)."""

    def __init__(
        self, message: str = "The AI service is unavailable right now. Nothing was changed. Please try again later."
    ) -> None:
        super().__init__(message)


class AILimitReachedError(AppError):
    """The student has used today's AI requests. Becomes 429 (ADR-024)."""
