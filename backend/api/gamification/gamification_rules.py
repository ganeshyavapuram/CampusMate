"""The reward rules: pure values and functions, no database, no HTTP (US-034 to US-037)."""
from datetime import date, timedelta

# Quizzes earn no XP in this version (US-019).
XP_ASSIGNMENT = 20
XP_SESSION = 10

STREAK_BADGE_DAYS = 7
SEVEN_DAY_STREAK = "7_DAY_STREAK"


def next_streak(current: int, last_activity: date | None, today: date) -> int:
    """The streak after an activity today."""
    if last_activity == today:
        return current
    if last_activity == today - timedelta(days=1):
        return current + 1
    return 1


def streak_on(current: int, last_activity: date | None, today: date) -> int:
    """The streak to show: 0 once a whole day has passed without activity (US-035)."""
    if last_activity is None or last_activity < today - timedelta(days=1):
        return 0
    return current
