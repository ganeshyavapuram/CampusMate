"""The attendance maths: pure functions, no database, no HTTP (US-032, US-033).

`threshold` is the required percentage as a whole number, from settings (ADR-013). Comparisons use
whole numbers only, so 18 of 24 is exactly 75% and never 74.999...

At 75% the general formulas below reduce to the ones in the synopsis: classes needed is
3 * total - 4 * attended, and classes that can be missed is (4 * attended - 3 * total) // 3.
"""
from typing import Literal

AttendanceStatus = Literal["none", "ok", "at_risk", "below"]


def percentage(attended: int, total: int) -> float | None:
    """Attendance to one decimal place, or None when no class has been logged."""
    if total == 0:
        return None
    # Halves round up, as on paper; round() would send 81.25 down to 81.2.
    return (attended * 2000 + total) // (2 * total) / 10


def is_below(attended: int, total: int, threshold: int) -> bool:
    return attended * 100 < threshold * total


def classes_needed(attended: int, total: int, threshold: int) -> int:
    """How many classes in a row to attend to reach the threshold again."""
    shortfall = threshold * total - 100 * attended
    return max(0, -(-shortfall // (100 - threshold)))  # rounded up


def classes_can_miss(attended: int, total: int, threshold: int) -> int:
    """How many classes in a row can be missed without dropping below the threshold."""
    return max(0, (100 * attended - threshold * total) // threshold)


def attendance_status(attended: int, total: int, threshold: int) -> AttendanceStatus:
    """One of: none (nothing logged), below, at_risk (one more absence drops it below), ok."""
    if total == 0:
        return "none"
    if is_below(attended, total, threshold):
        return "below"
    return "at_risk" if classes_can_miss(attended, total, threshold) == 0 else "ok"


def needs_warning(attended: int, total: int, threshold: int) -> bool:
    return attendance_status(attended, total, threshold) in ("below", "at_risk")
