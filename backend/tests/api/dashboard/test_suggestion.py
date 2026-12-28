"""AI-05: the daily study suggestion (US-009, ADR-012)."""
from datetime import UTC, date, datetime

import pytest
from sqlalchemy import func, select

from core.exceptions import AIUnavailableError
from db.models import AiUsage, Assignment, DailySuggestion, Subject
from tests.fakes import bearer

SUGGESTION = "/api/v1/dashboard/suggestion"
PRIYA = bearer("priya-token")
ARJUN = bearer("arjun-token")


@pytest.fixture()
def api(client, db_session, fake_verify, fake_ai, monkeypatch):
    set_time(monkeypatch, 21, 8)
    return client


def set_time(monkeypatch, day, hour):
    monkeypatch.setattr("utils.dates.utc_now", lambda: datetime(2026, 10, day, hour, 0, tzinfo=UTC))


def add_subject(api, headers=PRIYA, name="DBMS"):
    return api.post("/api/v1/subjects", json={"name": name}, headers=headers).json()["id"]


def ask(api, headers=PRIYA):
    return api.get(SUGGESTION, headers=headers)


def test_the_same_suggestion_all_day_and_a_new_one_the_next_day(api, fake_ai, monkeypatch):
    add_subject(api)
    fake_ai.replies = ["Revise joins in DBMS today.", "Practise DBMS queries."]
    assert ask(api).json() == {"text": "Revise joins in DBMS today."}
    set_time(monkeypatch, 21, 23)
    assert ask(api).json() == {"text": "Revise joins in DBMS today."}
    assert len(fake_ai.prompts) == 1
    set_time(monkeypatch, 22, 0)
    assert ask(api).json() == {"text": "Practise DBMS queries."}


def test_the_day_is_the_students_own(api, fake_ai, monkeypatch):
    add_subject(api)
    api.patch("/api/v1/users/me", json={"time_zone": "Asia/Kolkata"}, headers=PRIYA)
    fake_ai.replies = ["DBMS first.", "DBMS again."]
    set_time(monkeypatch, 21, 18)  # 23:30 in India
    ask(api)
    set_time(monkeypatch, 21, 19)  # 00:30 the next day in India
    assert ask(api).json() == {"text": "DBMS again."}


def test_a_student_without_subjects_gets_none_and_no_ai_request_is_made(api, fake_ai):
    assert ask(api).json() == {"text": None}
    assert fake_ai.prompts == []


@pytest.mark.parametrize(
    "reply", [AIUnavailableError(), "", "Study something useful today.", "DBMS " + "very " * 80]
)
def test_a_failure_saves_nothing_and_the_next_load_tries_again(api, fake_ai, db_session, reply):
    add_subject(api)
    fake_ai.replies = [reply, "Revise dbms today."]
    assert ask(api).status_code == 503
    assert db_session.scalar(select(func.count()).select_from(DailySuggestion)) == 0
    assert ask(api).json() == {"text": "Revise dbms today."}


def test_it_may_name_an_assignment_and_the_prompt_holds_no_personal_data(api, fake_ai, db_session):
    subject_id = add_subject(api)
    db_session.add_all([
        Assignment(subject_id=subject_id, title="ER diagram", due_date=date(2026, 10, 22)),
        Assignment(subject_id=subject_id, title="Old essay", due_date=date(2026, 10, 1), status="completed"),
    ])
    db_session.commit()
    fake_ai.replies = ['"Finish the ER diagram\n first."']
    assert ask(api).json() == {"text": "Finish the ER diagram first."}
    prompt = fake_ai.prompts[0]
    assert "ER diagram" in prompt and "2026-10-22" in prompt
    assert "Old essay" not in prompt
    assert "Priya" not in prompt and "@" not in prompt


def test_the_daily_ai_limit_applies(api, fake_ai, db_session):
    user_id = db_session.get(Subject, add_subject(api)).user_id
    db_session.add(AiUsage(user_id=user_id, date=date(2026, 10, 21), count=20))
    db_session.commit()
    assert ask(api).status_code == 429
    assert fake_ai.prompts == []


def test_each_student_has_their_own(api, fake_ai):
    add_subject(api)
    add_subject(api, ARJUN, "Java")
    fake_ai.replies = ["Do DBMS.", "Do Java."]
    assert ask(api).json() == {"text": "Do DBMS."}
    assert ask(api, ARJUN).json() == {"text": "Do Java."}
