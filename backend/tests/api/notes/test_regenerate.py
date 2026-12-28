"""NOTE-11: a new summary or quiz never costs the student the old one (US-022, ADR-018, ADR-024)."""
import json

import pytest
from sqlalchemy import select

from core.config import get_settings
from core.exceptions import AIUnavailableError
from db.models import AiUsage
from tests.api.notes.test_notes import ARJUN, NOTES, PRIYA, new_subject, upload
from tests.api.notes.test_quiz import GOOD, SEVEN, get_quiz
from tests.api.notes.test_quiz_attempts import CORRECT, history, submit

NEW_QUIZ = json.dumps(list(reversed(json.loads(GOOD))))


@pytest.fixture()
def api(client, db_session, fake_verify):
    return client


@pytest.fixture()
def note(api, fake_ai):
    """A note with a summary, a quiz and one attempt; two AI requests used."""
    fake_ai.replies = ["- old summary", GOOD]
    note_id = upload(api, new_subject(api, "DBMS")).json()["id"]
    api.post(f"{NOTES}/{note_id}/summary", headers=PRIYA)
    get_quiz(api, note_id)
    submit(api, note_id, CORRECT)
    return note_id


def regenerate(api, note_id, what, headers=PRIYA):
    return api.post(f"{NOTES}/{note_id}/{what}/regenerate", headers=headers)


def saved_summary(api, note_id):
    return api.get(f"{NOTES}/{note_id}", headers=PRIYA).json()["summary"]


def test_a_successful_regenerate_replaces_the_result_and_counts_as_a_request(api, note, fake_ai, db_session):
    old_quiz = get_quiz(api, note).json()
    fake_ai.replies = ["- new summary", NEW_QUIZ]
    assert regenerate(api, note, "summary").json()["summary"] == "- new summary"
    assert regenerate(api, note, "quiz").json() == list(reversed(old_quiz))
    assert saved_summary(api, note) == "- new summary"
    assert get_quiz(api, note).json() == list(reversed(old_quiz))
    assert db_session.scalar(select(AiUsage.count)) == 4


def test_past_attempts_are_kept(api, note, fake_ai):
    before = history(api, note).json()
    fake_ai.replies = [NEW_QUIZ]
    regenerate(api, note, "quiz")
    assert history(api, note).json() == before != {"attempts": [], "best": None}


def test_a_failure_leaves_both_unchanged(api, note, fake_ai):
    old_quiz = get_quiz(api, note).json()
    fake_ai.replies = [AIUnavailableError(), AIUnavailableError(), SEVEN]
    assert [regenerate(api, note, what).status_code for what in ("summary", "quiz", "quiz")] == [503, 503, 503]
    assert saved_summary(api, note) == "- old summary"
    assert get_quiz(api, note).json() == old_quiz


def test_the_daily_limit_applies(api, note, monkeypatch):
    monkeypatch.setattr(get_settings(), "ai_daily_limit", 2)
    assert regenerate(api, note, "summary").status_code == 429
    assert saved_summary(api, note) == "- old summary"


def test_another_students_note_is_not_found(api, note):
    assert regenerate(api, note, "summary", ARJUN).status_code == 404
    assert regenerate(api, note, "quiz", ARJUN).status_code == 404
