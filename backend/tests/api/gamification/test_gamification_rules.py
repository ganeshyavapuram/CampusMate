"""The reward rules on their own, without a database (US-034 to US-037)."""
from datetime import date

import pytest

from api.gamification.gamification_rules import next_streak, streak_on

TODAY = date(2026, 10, 19)
YESTERDAY = date(2026, 10, 18)
TWO_DAYS_AGO = date(2026, 10, 17)


@pytest.mark.parametrize(
    ("current", "last", "expected"),
    [(0, None, 1), (3, TODAY, 3), (3, YESTERDAY, 4), (3, TWO_DAYS_AGO, 1)],
)
def test_the_streak_after_an_activity_today(current, last, expected):
    assert next_streak(current, last, TODAY) == expected


@pytest.mark.parametrize(
    ("last", "expected"),
    [(TODAY, 5), (YESTERDAY, 5), (TWO_DAYS_AGO, 0), (None, 0)],
)
def test_the_streak_shown_today(last, expected):
    assert streak_on(5, last, TODAY) == expected
