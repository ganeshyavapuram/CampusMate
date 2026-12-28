"""ATT-02: the attendance maths, including synopsis cases TC-05 (18 of 24) and TC-06 (17 of 24)."""
import pytest

from api.attendance.attendance_calculations import (
    attendance_status,
    classes_can_miss,
    classes_needed,
    is_below,
    needs_warning,
    percentage,
)

REQUIRED = 75


@pytest.mark.parametrize(
    ("attended", "total", "percent", "needed", "can_miss", "status", "warning"),
    [
        (18, 24, 75.0, 0, 0, "at_risk", True),  # TC-05
        (17, 24, 70.8, 4, 0, "below", True),  # TC-06
        (21, 24, 87.5, 0, 4, "ok", False),
        (20, 24, 83.3, 0, 2, "ok", False),
        (0, 0, None, 0, 0, "none", False),
        (0, 1, 0.0, 3, 0, "below", True),
        (1, 1, 100.0, 0, 0, "at_risk", True),
        (24, 24, 100.0, 0, 8, "ok", False),
        (13, 16, 81.3, 0, 1, "ok", False),  # 81.25 rounds up
    ],
)
def test_the_75_percent_rule(attended, total, percent, needed, can_miss, status, warning):
    assert percentage(attended, total) == percent
    assert classes_needed(attended, total, REQUIRED) == needed
    assert classes_can_miss(attended, total, REQUIRED) == can_miss
    assert attendance_status(attended, total, REQUIRED) == status
    assert needs_warning(attended, total, REQUIRED) is warning


def test_the_formulas_match_the_synopsis():
    for total in range(1, 60):
        for attended in range(total + 1):
            assert classes_needed(attended, total, REQUIRED) == max(0, 3 * total - 4 * attended)
            assert classes_can_miss(attended, total, REQUIRED) == max(0, (4 * attended - 3 * total) // 3)


@pytest.mark.parametrize("threshold", [50, 60, 75, 80, 85])
def test_the_answers_are_exact_for_any_threshold(threshold):
    """Attending "needed" classes is just enough; missing "can miss" is safe and one more is not."""
    for total in range(1, 40):
        for attended in range(total + 1):
            needed = classes_needed(attended, total, threshold)
            assert not is_below(attended + needed, total + needed, threshold)
            if needed:
                assert is_below(attended + needed - 1, total + needed - 1, threshold)
            else:
                spare = classes_can_miss(attended, total, threshold)
                assert not is_below(attended, total + spare, threshold)
                assert is_below(attended, total + spare + 1, threshold)
