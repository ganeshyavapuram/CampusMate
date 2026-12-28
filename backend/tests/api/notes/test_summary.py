"""NOTE-04: AI summaries (US-016, US-017, ADR-018, ADR-022, ADR-024)."""
import pytest
from sqlalchemy import select

from api.notes.notes_prompts import MAX_WORDS, summary_prompt
from core.exceptions import AIUnavailableError
from db.models import AiUsage
from tests.api.notes.test_notes import ARJUN, NOTES, PRIYA, new_subject, upload


@pytest.fixture()
def api(client, db_session, fake_verify):
    return client


@pytest.fixture()
def note(api):
    return upload(api, new_subject(api, "DBMS")).json()["id"]


def summarize(api, note_id, headers=PRIYA):
    return api.post(f"{NOTES}/{note_id}/summary", headers=headers)


def test_the_summary_is_made_once_and_reused(api, note, fake_ai, db_session):
    fake_ai.replies = ["- Joins match rows", "- something else"]
    assert summarize(api, note).json()["summary"] == "- Joins match rows"
    assert summarize(api, note).json()["summary"] == "- Joins match rows"
    assert api.get(f"{NOTES}/{note}", headers=PRIYA).json()["summary"] == "- Joins match rows"
    assert len(fake_ai.prompts) == 1
    assert db_session.scalar(select(AiUsage.count)) == 1


def test_if_the_ai_fails_no_summary_is_saved_and_it_can_be_retried(api, note, fake_ai):
    fake_ai.replies = [AIUnavailableError(), "- Joins match rows"]
    failed = summarize(api, note)
    assert failed.status_code == 503 and "try again later" in failed.json()["detail"]
    assert api.get(f"{NOTES}/{note}", headers=PRIYA).json()["summary"] is None
    assert summarize(api, note).status_code == 200


def test_the_prompt_holds_the_note_but_not_the_student(api, note, fake_ai):
    fake_ai.replies = ["- ok"]
    summarize(api, note)
    assert "Normalisation removes" in fake_ai.prompts[0]
    assert "Priya" not in fake_ai.prompts[0] and "example.com" not in fake_ai.prompts[0]


def test_a_long_note_is_cut_and_says_so(api):
    text = "\n".join(f"word{n}" for n in range(MAX_WORDS + 1))
    prompt = summary_prompt(text)
    assert f"word{MAX_WORDS - 1}\n" in prompt and f"word{MAX_WORDS}\n" not in prompt
    subject = new_subject(api, "DBMS")
    assert upload(api, subject, "long.txt", text.encode()).json()["is_shortened"] is True
    assert upload(api, subject, "short.txt", b"short note").json()["is_shortened"] is False


def test_another_students_note_is_not_found(api, note, fake_ai):
    assert summarize(api, note, ARJUN).status_code == 404
    assert fake_ai.prompts == []
