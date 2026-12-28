"""The rules every AI timetable must follow (US-010). Pure functions: no database, no AI."""
from dataclasses import dataclass
from datetime import date

# A weak subject gets at least this many times the minutes of a comparable subject (US-010).
WEAK_FACTOR = 1.5


@dataclass(frozen=True)
class PlanSubject:
    id: str
    name: str
    is_weak: bool
    exam_date: date | None
