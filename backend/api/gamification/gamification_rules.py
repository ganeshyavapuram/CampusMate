"""The reward rules: pure values and functions, no database, no HTTP (US-034 to US-037)."""
from collections.abc import Callable
from dataclasses import dataclass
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


XP_PER_LEVEL = 100


def level_for(xp: int) -> int:
    return xp // XP_PER_LEVEL + 1


def xp_to_next_level(xp: int) -> int:
    return XP_PER_LEVEL - xp % XP_PER_LEVEL


@dataclass(frozen=True)
class Progress:
    """The facts badge conditions look at."""

    streak: int
    assignments_completed: int
    sessions_completed: int
    perfect_quizzes: int


@dataclass(frozen=True)
class Badge:
    code: str
    name: str
    condition: str  # shown to the student while the badge is locked
    is_met: Callable[[Progress], bool]


# To add a badge, add one entry (ADR-009, US-036).
BADGES = [
    Badge(
        "FIRST_STEP",
        "First Step",
        "Complete your first assignment or study session.",
        lambda p: p.assignments_completed + p.sessions_completed >= 1,
    ),
    Badge(
        SEVEN_DAY_STREAK,
        "7-Day Streak",
        "Complete something 7 days in a row.",
        lambda p: p.streak >= STREAK_BADGE_DAYS,
    ),
    Badge("ASSIGNMENT_ACE", "Assignment Ace", "Complete 10 assignments.", lambda p: p.assignments_completed >= 10),
    Badge("PERFECT_SCORE", "Perfect Score", "Get every question right on a quiz.", lambda p: p.perfect_quizzes >= 1),
]
