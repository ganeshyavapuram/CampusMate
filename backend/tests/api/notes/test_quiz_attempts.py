"""NOTE-08: marking quizzes and past scores (US-019, US-020)."""
from datetime import UTC, datetime, timedelta

import pytest

from tests.api.notes.test_notes import ARJUN, NOTES, PRIYA, new_subject, upload
from tests.api.notes.test_quiz import GOOD, get_quiz

CORRECT = [1, 0, 2, 3, 0, 1, 2, 3]
SIX_RIGHT = [1, 0, 2, 3, 0, 1, 0, None]


@pytest.fixture()
def api(client, db_session, fake_verify):
    return client


@pytest.fixture()
def note(api, fake_ai):
    fake_ai.replies = [GOOD]
    note_id = upload(api, new_subject(api, "DBMS")).json()["id"]
    get_quiz(api, note_id)
    return note_id


def submit(api, note_id, answers, headers=PRIYA):
    return api.post(f"{NOTES}/{note_id}/quiz/attempts", json={"answers": answers}, headers=headers)


def history(api, note_id, headers=PRIYA):
    return api.get(f"{NOTES}/{note_id}/quiz/attempts", headers=headers)


def test_six_right_answers_give_6_of_8_and_no_xp(api, note):
    result = submit(api, note, SIX_RIGHT)
    assert result.status_code == 201
    body = result.json()
    assert (body["score"], body["total"], body["correct_answers"], body["new_badges"]) == (6, 8, CORRECT, [])
    assert api.get("/api/v1/rewards", headers=PRIYA).json()["xp_total"] == 0


def test_a_perfect_score_unlocks_its_badge_once(api, note):
    assert submit(api, note, CORRECT).json()["new_badges"] == ["Perfect Score"]
    assert submit(api, note, CORRECT).json()["new_badges"] == []


def test_history_is_newest_first_with_the_best_score(api, note, monkeypatch):
    assert history(api, note).json() == {"attempts": [], "best": None}
    start = datetime(2026, 10, 19, 8, 0, tzinfo=UTC)
    for n, answers in enumerate([[None] * 8, CORRECT, SIX_RIGHT]):
        monkeypatch.setattr("api.notes.quiz_service.utc_now", lambda n=n: start + timedelta(minutes=n))
        submit(api, note, answers)
    body = history(api, note).json()
    assert [a["score"] for a in body["attempts"]] == [6, 8, 0]
    assert body["best"]["score"] == 8
    assert body["attempts"][0]["taken_at"] == "2026-10-19T08:02:00Z"


@pytest.mark.parametrize("answers", [[], CORRECT[:7], [4] + CORRECT[1:], [-1] + CORRECT[1:]])
def test_malformed_answers_are_rejected(api, note, answers):
    assert submit(api, note, answers).status_code == 422
    assert history(api, note).json()["attempts"] == []


def test_a_note_without_a_quiz_or_of_another_student_is_not_found(api, note):
    other = upload(api, new_subject(api, "Maths")).json()["id"]
    assert submit(api, other, CORRECT).status_code == 404
    assert submit(api, note, CORRECT, ARJUN).status_code == 404
    assert history(api, note, ARJUN).status_code == 404
