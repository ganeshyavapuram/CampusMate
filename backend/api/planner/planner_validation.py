"""The rules every AI timetable must follow (US-010). Pure functions: no database, no AI."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date

from api.planner.planner_schemas import PlannedSession

# A weak subject gets at least this many times the minutes of a comparable subject (US-010).
WEAK_FACTOR = 1.5


@dataclass(frozen=True)
class PlanSubject:
    id: str
    name: str
    is_weak: bool
    exam_date: date | None


def timetable_error(
    sessions: list[PlannedSession],
    subjects: list[PlanSubject],
    daily_hours: float,
    today: date,
    last_day: date,
    must_include: set[str] = frozenset(),
) -> str | None:
    """The first rule the plan breaks, for the server log, or None if it follows them all."""
    by_id = {s.id: s for s in subjects}
    per_day: dict[date, int] = defaultdict(int)
    per_subject: dict[str, int] = defaultdict(int)

    for session in sessions:
        subject = by_id.get(session.subject_id)
        if subject is None:
            return "a session is for a subject that was not chosen"
        if session.duration_minutes <= 0:
            return "a session has no length"
        if session.date < today:
            return f"{session.date} is in the past"
        if session.date > last_day:
            return f"{session.date} is after the last day of the plan"
        if subject.exam_date is not None and session.date > subject.exam_date:
            return f"{session.date} is after that subject's exam"
        per_day[session.date] += session.duration_minutes
        per_subject[session.subject_id] += session.duration_minutes

    for day, minutes in per_day.items():
        if minutes > daily_hours * 60:
            return f"{day} has {minutes} minutes, more than {daily_hours} hours"
    if not sessions:
        return "the plan is empty"
    for subject in subjects:
        if (subject.exam_date is not None or subject.id in must_include) and not per_subject[subject.id]:
            return "a subject with an exam has no session"
    for weak in subjects:
        for other in subjects:
            if _comparable(weak, other) and per_subject[weak.id] < WEAK_FACTOR * per_subject[other.id]:
                return f"a weak subject gets less than {WEAK_FACTOR} times the minutes of another subject"
    return None


def _comparable(weak: PlanSubject, other: PlanSubject) -> bool:
    """Whether the weak subject must get more time: the other isn't weak and its exam is the same day or later."""
    if not weak.is_weak or other.is_weak or weak.exam_date is None or other.exam_date is None:
        return False
    return other.exam_date >= weak.exam_date
