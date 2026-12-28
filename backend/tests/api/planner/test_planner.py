"""Study planner API tests (US-010 to US-015)."""
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import select

from core.exceptions import AIUnavailableError
from db.models import StudySession, Subject, User
from tests.fakes import bearer

PLANNER = "/api/v1/planner"
PRIYA = bearer("priya-token")
ARJUN = bearer("arjun-token")
TODAY = date(2026, 10, 19)
GOOD = (Path(__file__).parents[2] / "fixtures" / "timetable_ok.json").read_text()


@pytest.fixture()
def api(client, db_session, fake_verify, monkeypatch):
    monkeypatch.setattr("utils.dates.utc_now", lambda: datetime(2026, 10, 19, 8, 0, tzinfo=UTC))
    return client


@pytest.fixture()
def subjects(api, db_session):
    """Priya's subjects, with the ids that tests/fixtures/timetable_ok.json uses."""
    api.get("/api/v1/users/me", headers=PRIYA)
    user = db_session.scalar(select(User))
    db_session.add_all([
        Subject(id="dbms", user_id=user.id, name="DBMS", is_weak_subject=True, exam_date=date(2026, 10, 24)),
        Subject(id="maths", user_id=user.id, name="Maths", exam_date=date(2026, 10, 26)),
        Subject(id="old", user_id=user.id, name="History", exam_date=date(2026, 10, 18)),
    ])
    db_session.commit()
    return ["dbms", "maths"]


def generate(api, subject_ids, hours=2, headers=PRIYA):
    return api.post(f"{PLANNER}/generate", json={"subject_ids": subject_ids, "daily_hours": hours}, headers=headers)


def sessions(api, query="", headers=PRIYA):
    return api.get(f"{PLANNER}/sessions{query}", headers=headers).json()


@pytest.fixture(autouse=True)
def ai(fake_ai):
    """The AI answers with the good plan unless a test changes ai.replies."""
    fake_ai.replies = [GOOD] * 5
    return fake_ai


def test_generating_creates_sessions_ordered_by_date(api, subjects):
    response = generate(api, subjects)
    assert response.status_code == 200
    listed = sessions(api)
    assert listed == response.json() != []
    assert [s["scheduled_date"] for s in listed] == sorted(s["scheduled_date"] for s in listed)
    assert {s["status"] for s in listed} == {"planned"}


@pytest.mark.parametrize("hours", [0, -1, 0.7, 12.5])
def test_invalid_hours_are_rejected(api, subjects, hours):
    assert generate(api, subjects, hours).status_code == 422
    assert sessions(api) == []


def test_choosing_no_subject_or_one_whose_exam_has_passed_is_rejected(api, subjects):
    assert generate(api, []).status_code == 422
    response = generate(api, ["dbms", "old"])
    assert response.status_code == 422
    assert "History" in response.json()["detail"]
    assert sessions(api) == []


def test_another_students_subjects_and_sessions_are_out_of_reach(api, subjects):
    generate(api, subjects)
    assert generate(api, subjects, headers=ARJUN).status_code == 404
    assert sessions(api, headers=ARJUN) == []


def test_one_week_can_be_requested(api, subjects, db_session):
    db_session.add_all(
        StudySession(subject_id="dbms", scheduled_date=TODAY + timedelta(days=d), duration_minutes=30)
        for d in (-1, 0, 6, 7)
    )
    db_session.commit()
    week = sessions(api, "?start=2026-10-19&end=2026-10-25")
    assert [s["scheduled_date"] for s in week] == ["2026-10-19", "2026-10-25"]
    assert [s["not_marked"] for s in sessions(api)] == [True, False, False, False]


# --- PLAN-04: the AI makes the plan ------------------------------------------------------------


def add_sessions(db, *rows):
    """rows of (days from today, status), all for DBMS and 25 minutes long."""
    made = [
        StudySession(subject_id="dbms", scheduled_date=TODAY + timedelta(days=d), duration_minutes=25, status=status)
        for d, status in rows
    ]
    db.add_all(made)
    db.commit()
    return [s.id for s in made]


def test_a_new_plan_replaces_only_planned_sessions_from_today_on(api, subjects, db_session):
    ids = add_sessions(db_session, (-1, "planned"), (-1, "missed"), (0, "completed"), (0, "planned"), (3, "planned"))
    generate(api, subjects)
    listed = {s["id"] for s in sessions(api)}
    assert listed >= set(ids[:3])
    assert not listed & set(ids[3:])
    assert len(listed) == 3 + 7


BROKEN = GOOD.replace("2026-10-25", "2026-10-29")


@pytest.mark.parametrize("reply", [AIUnavailableError(), "not json", BROKEN])
def test_when_the_ai_fails_the_old_plan_is_unchanged(api, subjects, db_session, ai, reply):
    add_sessions(db_session, (0, "planned"), (3, "planned"))
    before = sessions(api)
    ai.replies = [reply]
    response = generate(api, subjects, hours=2.5)
    assert response.status_code == 503
    assert "try again later" in response.json()["detail"]
    assert sessions(api) == before
    assert api.get("/api/v1/users/me", headers=PRIYA).json()["daily_study_hours"] is None


def test_the_hours_are_saved_and_the_request_counts_towards_the_limit(api, subjects, monkeypatch, ai):
    from core.config import get_settings

    monkeypatch.setattr(get_settings(), "ai_daily_limit", 1)
    assert generate(api, subjects, hours=2.5).status_code == 200
    assert api.get("/api/v1/users/me", headers=PRIYA).json()["daily_study_hours"] == 2.5
    assert generate(api, subjects).status_code == 429
    assert len(ai.prompts) == 1


def test_invalid_input_never_reaches_the_ai(api, subjects, ai):
    generate(api, subjects, 0)
    generate(api, ["old"])
    assert ai.prompts == []


# --- PLAN-05: completed and missed -------------------------------------------------------------


def mark(api, session_id, action, headers=PRIYA):
    return api.post(f"{PLANNER}/sessions/{session_id}/{action}", headers=headers)


def by_id(api):
    return {s["id"]: s for s in sessions(api)}


def test_completing_a_session_is_safe_to_repeat(api, subjects, db_session):
    (today_id, past_id) = add_sessions(db_session, (0, "planned"), (-2, "planned"))
    for session_id in (today_id, past_id, today_id):
        response = mark(api, session_id, "complete")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"


@pytest.mark.parametrize("action", ["complete", "missed"])
def test_a_future_session_cannot_be_marked(api, subjects, db_session, ai, action):
    (session_id,) = add_sessions(db_session, (1, "planned"))
    assert mark(api, session_id, action).status_code == 422
    assert by_id(api)[session_id]["status"] == "planned"
    assert ai.prompts == []


def test_a_marked_session_cannot_be_switched(api, subjects, db_session):
    done, missed = add_sessions(db_session, (0, "completed"), (0, "missed"))
    assert mark(api, done, "missed").status_code == 409
    assert mark(api, missed, "complete").status_code == 409


def test_missing_a_session_replaces_only_the_remaining_planned_ones(api, subjects, db_session, ai):
    missed, done, old_missed, unmarked, later = add_sessions(
        db_session, (0, "planned"), (0, "completed"), (-2, "missed"), (-1, "planned"), (2, "planned")
    )
    db_session.add(StudySession(subject_id="maths", scheduled_date=TODAY, duration_minutes=20))
    db_session.commit()
    body = mark(api, missed, "missed").json()
    assert body["replanned"] is True and body["session"]["status"] == "missed"
    after = by_id(api)
    assert [after[i]["status"] for i in (missed, done, old_missed, unmarked)] == [
        "missed", "completed", "missed", "planned",
    ]
    assert later not in after
    assert all(s["scheduled_date"] >= "2026-10-19" for i, s in after.items() if i not in (old_missed, unmarked))
    assert '"dbms"' in ai.prompts[0] and '"maths"' in ai.prompts[0] and '"old"' not in ai.prompts[0]


def test_if_the_replan_fails_the_mark_is_kept_and_it_can_be_retried(api, subjects, db_session, ai):
    missed, later = add_sessions(db_session, (0, "planned"), (2, "planned"))
    db_session.add(StudySession(subject_id="maths", scheduled_date=TODAY, duration_minutes=20))
    db_session.commit()
    ai.replies = [AIUnavailableError(), GOOD]
    body = mark(api, missed, "missed").json()
    assert body["replanned"] is False and "unchanged" in body["message"]
    assert (by_id(api)[missed]["status"], by_id(api)[later]["status"]) == ("missed", "planned")

    assert mark(api, missed, "missed").json()["replanned"] is True
    assert later not in by_id(api)


def test_a_missed_session_for_a_finished_exam_needs_no_ai(api, subjects, db_session, ai):
    session = StudySession(subject_id="old", scheduled_date=TODAY - timedelta(days=2), duration_minutes=30)
    db_session.add(session)
    db_session.commit()
    assert mark(api, session.id, "missed").json()["replanned"] is True
    assert ai.prompts == []


def test_another_students_session_is_not_found(api, subjects, db_session):
    (session_id,) = add_sessions(db_session, (0, "planned"))
    assert mark(api, session_id, "complete", ARJUN).status_code == 404
    assert mark(api, session_id, "missed", ARJUN).status_code == 404


# --- PLAN-07: regenerate and not marked --------------------------------------------------------


def save_hours(api, hours=2):
    assert api.patch("/api/v1/users/me", json={"daily_study_hours": hours}, headers=PRIYA).status_code == 200


def test_the_preview_counts_exactly_what_regenerating_replaces(api, subjects, db_session, ai):
    save_hours(api)
    kept = add_sessions(db_session, (-1, "planned"), (0, "completed"), (-3, "missed"))
    replaced = add_sessions(db_session, (0, "planned"), (4, "planned"))
    preview = api.get(f"{PLANNER}/regenerate-preview", headers=PRIYA).json()
    assert preview == {"sessions_to_replace": 2}

    assert api.post(f"{PLANNER}/regenerate", headers=PRIYA).status_code == 200
    after = by_id(api)
    assert set(kept) <= set(after) and not set(replaced) & set(after)
    assert [after[i]["status"] for i in kept] == ["planned", "completed", "missed"]
    assert '"old"' not in ai.prompts[0]


def test_a_failed_regenerate_leaves_the_plan_unchanged(api, subjects, db_session, ai):
    save_hours(api)
    add_sessions(db_session, (0, "planned"), (4, "planned"))
    before = sessions(api)
    ai.replies = [AIUnavailableError()]
    assert api.post(f"{PLANNER}/regenerate", headers=PRIYA).status_code == 503
    assert sessions(api) == before


def test_regenerating_needs_hours_and_a_subject(api, subjects, ai):
    assert api.post(f"{PLANNER}/regenerate", headers=PRIYA).status_code == 422
    api.patch("/api/v1/users/me", json={"daily_study_hours": 2}, headers=ARJUN)
    assert api.post(f"{PLANNER}/regenerate", headers=ARJUN).status_code == 422
    assert ai.prompts == []


def test_unmarked_lists_only_past_planned_sessions_and_keeps_their_status(api, subjects, db_session):
    yesterday, *_ = add_sessions(db_session, (-1, "planned"), (-1, "completed"), (0, "planned"), (1, "planned"))
    for _ in range(2):
        unmarked = api.get(f"{PLANNER}/unmarked", headers=PRIYA).json()
        assert [(s["id"], s["status"]) for s in unmarked] == [(yesterday, "planned")]
    assert api.get(f"{PLANNER}/unmarked", headers=ARJUN).json() == []
