"""AI-06: the daily limit on AI requests (US-016, ADR-024, ADR-020)."""
from datetime import UTC, datetime

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from core import http_errors
from core.exceptions import AILimitReachedError, AIUnavailableError
from db.models import AiUsage, User
from utils.ai_quota import ask_ai_for

EVENING = datetime(2026, 10, 19, 18, 0, tzinfo=UTC)  # 23:30 in India
AFTER_MIDNIGHT = datetime(2026, 10, 19, 18, 31, tzinfo=UTC)  # 00:01 in India, the same day in UTC


@pytest.fixture()
def student(db_session, monkeypatch):
    monkeypatch.setattr("utils.dates.utc_now", lambda: EVENING)
    return make_student(db_session)


def make_student(db, uid="u1"):
    user = User(firebase_uid=uid, name="Priya", email=f"{uid}@example.com", time_zone="Asia/Kolkata")
    db.add(user)
    db.commit()
    return user


def test_the_21st_request_is_refused_and_never_reaches_the_ai(db_session, student, fake_ai):
    fake_ai.replies = ["ok"] * 25
    for _ in range(20):
        ask_ai_for(db_session, student, "tip")
    with pytest.raises(HTTPException) as refused:
        http_errors.run(lambda: ask_ai_for(db_session, student, "tip"))
    assert refused.value.status_code == 429
    assert "resets at midnight" in refused.value.detail
    assert len(fake_ai.prompts) == 20


def test_the_count_starts_again_after_the_students_midnight(db_session, student, fake_ai, monkeypatch):
    fake_ai.replies = ["ok"] * 25
    for _ in range(20):
        ask_ai_for(db_session, student, "tip")
    with pytest.raises(AILimitReachedError):
        ask_ai_for(db_session, student, "tip")
    monkeypatch.setattr("utils.dates.utc_now", lambda: AFTER_MIDNIGHT)
    assert ask_ai_for(db_session, student, "tip") == "ok"


def test_students_have_separate_limits(db_session, student, fake_ai):
    other = make_student(db_session, "u2")
    fake_ai.replies = ["ok"] * 25
    for _ in range(20):
        ask_ai_for(db_session, student, "tip")
    assert ask_ai_for(db_session, other, "tip") == "ok"


def test_a_failed_request_counts_but_an_unconfigured_ai_does_not(db_session, student, fake_ai, monkeypatch):
    with pytest.raises(AIUnavailableError):
        ask_ai_for(db_session, student, "tip")
    monkeypatch.setattr("utils.ai_client.is_configured", lambda: False)
    with pytest.raises(AIUnavailableError):
        ask_ai_for(db_session, student, "tip")
    assert db_session.scalar(select(AiUsage.count)) == 1
