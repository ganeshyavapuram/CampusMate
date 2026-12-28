"""AI-03: the timetable prompt and reading the reply (US-010, ADR-022)."""
from datetime import date
from pathlib import Path

import pytest

from api.planner.planner_prompts import timetable_prompt
from api.planner.planner_schemas import PlannedSession
from api.planner.planner_service import generate_timetable
from api.planner.planner_validation import PlanSubject
from core.exceptions import AIUnavailableError
from db.models import User

TODAY = date(2026, 10, 19)
LAST_DAY = date(2026, 10, 26)
GOOD = (Path(__file__).parents[2] / "fixtures" / "timetable_ok.json").read_text()
SUBJECTS = [
    PlanSubject("dbms", "DBMS", True, date(2026, 10, 24)),
    PlanSubject("maths", "Maths", False, date(2026, 10, 26)),
    PlanSubject("art", "Art", False, None),
]


@pytest.fixture()
def student(db_session):
    user = User(firebase_uid="u1", name="Priya Sharma", email="priya@example.com")
    db_session.add(user)
    db_session.commit()
    return user


def ask(db, student):
    return generate_timetable(db, student, SUBJECTS, 2, TODAY, LAST_DAY)


def test_the_prompt_holds_every_fact_the_rules_need():
    prompt = timetable_prompt(SUBJECTS, 120, TODAY, LAST_DAY, set())
    for fact in ("2026-10-19", "2026-10-26", "120 minutes", '"dbms"', "DBMS", "2026-10-24", '["dbms", "maths"]'):
        assert fact in prompt
    assert '["dbms", "maths", "art"]' in timetable_prompt(SUBJECTS, 120, TODAY, LAST_DAY, {"art"})


def test_the_prompt_never_holds_the_students_name_or_email(db_session, student, fake_ai):
    fake_ai.replies = [GOOD]
    ask(db_session, student)
    assert "Priya" not in fake_ai.prompts[0] and "example.com" not in fake_ai.prompts[0]


@pytest.mark.parametrize("reply", [GOOD, f"```json\n{GOOD}```", f"Here is your plan:\n```\n{GOOD}\n```\nGood luck!"])
def test_a_good_reply_becomes_sessions_even_inside_a_code_fence(db_session, student, fake_ai, reply):
    fake_ai.replies = [reply]
    planned = ask(db_session, student)
    assert len(planned) == 7
    assert planned[0] == PlannedSession(date=TODAY, subject_id="dbms", duration_minutes=60)


@pytest.mark.parametrize("reply", ["Sorry, I can't.", '[{"date": "soon"}]', '{"sessions": []}', "[{", "```json\n```"])
def test_a_reply_that_is_not_the_right_json_gives_the_friendly_error(db_session, student, fake_ai, reply):
    fake_ai.replies = [reply]
    with pytest.raises(AIUnavailableError, match="try again later"):
        ask(db_session, student)
