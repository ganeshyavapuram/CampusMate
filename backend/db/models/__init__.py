"""Import every model here so Alembic sees all tables."""
from db.models.ai_usage import AiUsage
from db.models.assignment import Assignment
from db.models.attendance import Attendance
from db.models.class_schedule import ClassSchedule
from db.models.daily_suggestion import DailySuggestion
from db.models.gamification_record import GamificationRecord
from db.models.note import Note
from db.models.quiz_attempt import QuizAttempt
from db.models.study_session import StudySession
from db.models.subject import Subject
from db.models.user import User
from db.models.user_badge import UserBadge
from db.models.xp_event import XpEvent

__all__ = [
    "AiUsage",
    "Assignment",
    "Attendance",
    "ClassSchedule",
    "DailySuggestion",
    "GamificationRecord",
    "Note",
    "QuizAttempt",
    "StudySession",
    "Subject",
    "User",
    "UserBadge",
    "XpEvent",
]
