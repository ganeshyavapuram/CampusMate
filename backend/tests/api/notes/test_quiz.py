"""NOTE-06: generating and checking quizzes (US-018, ADR-008, ADR-018)."""
import json

import pytest

from core.exceptions import AIUnavailableError
from tests.api.notes.test_notes import ARJUN, FIXTURES, NOTES, PRIYA, new_subject, upload

GOOD = (FIXTURES / "quiz_ok.json").read_text()
SEVEN = (FIXTURES / "quiz_7_questions.json").read_text()


@pytest.fixture()
def api(client, db_session, fake_verify):
    return client


@pytest.fixture()
def note(api):
    return upload(api, new_subject(api, "DBMS")).json()["id"]


def get_quiz(api, note_id, headers=PRIYA):
    return api.post(f"{NOTES}/{note_id}/quiz", headers=headers)


def changed(**fields):
    """The good quiz with its first question changed."""
    quiz = json.loads(GOOD)
    quiz[0].update(fields)
    return json.dumps(quiz)


def test_a_valid_quiz_is_saved_and_returned_without_its_answers(api, note, fake_ai):
    fake_ai.replies = [f"```json\n{GOOD}\n```"]
    first = get_quiz(api, note)
    assert first.status_code == 200
    assert len(first.json()) == 8 and all(len(q["options"]) == 4 for q in first.json())
    assert "correct_index" not in first.text
    assert get_quiz(api, note).json() == first.json()
    assert len(fake_ai.prompts) == 1


@pytest.mark.parametrize(
    "reply",
    [
        SEVEN,
        json.dumps(json.loads(GOOD) + json.loads(GOOD)[:1]),
        changed(options=["a", "b", "c"]),
        changed(options=["a", "b", "c", "d", "e"]),
        changed(options=["Same", "same ", "c", "d"]),
        changed(options=["a", "b", "c", " "]),
        changed(correct_index=4),
        changed(correct_index=-1),
        changed(correct_index=[0, 1]),
        changed(question=""),
        "I can't do that.",
        AIUnavailableError(),
    ],
)
def test_an_invalid_quiz_is_rejected_and_nothing_is_saved(api, note, fake_ai, reply):
    fake_ai.replies = [reply, GOOD]
    assert get_quiz(api, note).status_code == 503
    assert get_quiz(api, note).status_code == 200  # nothing was saved, so the AI is asked again
    assert len(fake_ai.prompts) == 2


def test_another_students_note_is_not_found(api, note, fake_ai):
    assert get_quiz(api, note, ARJUN).status_code == 404
    assert fake_ai.prompts == []
