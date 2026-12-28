"""AI-04: each way a plan can break the rules is caught, and nothing is saved (US-010, ADR-018)."""
import json
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import select

from api.planner.planner_schemas import PlannedSession
from api.planner.planner_service import save_timetable
from api.planner.planner_validation import PlanSubject, timetable_error
from core.exceptions import AIUnavailableError
from db.models import StudySession, Subject, User

TODAY = date(2026, 10, 19)
LAST_DAY = date(2026, 10, 26)
DBMS = PlanSubject("dbms", "DBMS", True, date(2026, 10, 24))
MATHS = PlanSubject("maths", "Maths", False, date(2026, 10, 26))
GOOD = json.loads((Path(__file__).parents[2] / "fixtures" / "timetable_ok.json").read_text())


def plan(*changes, drop=None):
    """The good plan with some sessions added or a subject left out."""
    rows = [r for r in GOOD if r["subject_id"] != drop] + [
        {"date": d, "subject_id": s, "duration_minutes": m} for d, s, m in changes
    ]
    return [PlannedSession(**row) for row in rows]


def check(sessions, subjects=(DBMS, MATHS), hours=2, must_include=frozenset()):
    return timetable_error(sessions, list(subjects), hours, TODAY, LAST_DAY, must_include)


BAD_PLANS = {
    "past date": (plan(("2026-10-18", "dbms", 30)), "past"),
    "after its exam": (plan(("2026-10-25", "dbms", 30)), "after that subject's exam"),
    "after the plan": (plan(("2026-10-27", "maths", 30)), "after the last day"),
    "over the daily limit": (plan(("2026-10-19", "dbms", 31)), "more than"),
    "missing subject": (plan(drop="maths"), "no session"),
    "weak subject under 1.5 times": (plan(("2026-10-26", "maths", 31)), "1.5 times"),
    "no length": (plan(("2026-10-20", "dbms", 0)), "no length"),
    "unknown subject": (plan(("2026-10-20", "someone-elses", 30)), "not chosen"),
    "empty": ([], "empty"),
}


def test_the_good_plan_passes():
    assert check(plan()) is None


def test_exactly_the_limits_are_allowed():
    # 19 Oct reaches 120 of 120 minutes; DBMS then has 300 minutes and Maths 200, exactly 1.5 times.
    assert check(plan(("2026-10-19", "dbms", 30), ("2026-10-26", "maths", 50))) is None


@pytest.mark.parametrize(("sessions", "reason"), BAD_PLANS.values(), ids=BAD_PLANS.keys())
def test_each_broken_rule_is_named(sessions, reason):
    assert reason in check(sessions)


def test_the_weak_rule_only_compares_the_same_or_a_later_exam():
    urgent = PlanSubject("maths", "Maths", False, date(2026, 10, 23))
    sessions = [
        PlannedSession(date=TODAY, subject_id="maths", duration_minutes=90),
        PlannedSession(date=TODAY, subject_id="dbms", duration_minutes=30),
    ]
    assert check(sessions, (DBMS, urgent)) is None


def test_a_subject_without_an_exam_is_optional_unless_it_must_be_included():
    art = PlanSubject("art", "Art", False, None)
    assert check(plan(), (DBMS, MATHS, art)) is None
    assert "no session" in check(plan(), (DBMS, MATHS, art), must_include={"art"})


@pytest.fixture()
def saved_subjects(db_session):
    user = User(firebase_uid="u1", name="Priya", email="p@example.com")
    db_session.add(user)
    db_session.flush()
    db_session.add_all(Subject(id=s.id, user_id=user.id, name=s.name, exam_date=s.exam_date) for s in (DBMS, MATHS))
    db_session.commit()


def test_a_good_plan_saves_every_session(db_session, saved_subjects):
    save_timetable(db_session, plan(), [DBMS, MATHS], 2, TODAY, LAST_DAY)
    db_session.commit()
    saved = db_session.scalars(select(StudySession)).all()
    assert len(saved) == len(GOOD) and {s.status for s in saved} == {"planned"}


@pytest.mark.parametrize("sessions", [p[0] for p in BAD_PLANS.values()], ids=BAD_PLANS.keys())
def test_a_bad_plan_saves_nothing(db_session, saved_subjects, sessions):
    with pytest.raises(AIUnavailableError):
        save_timetable(db_session, sessions, [DBMS, MATHS], 2, TODAY, LAST_DAY)
    db_session.commit()
    assert db_session.scalars(select(StudySession)).all() == []
