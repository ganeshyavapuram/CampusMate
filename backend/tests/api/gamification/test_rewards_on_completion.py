"""GAME-03: completing work gives XP, streak and badges once, together with the status change (US-034 to US-036)."""
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from db.models import Assignment, StudySession, Subject, User
from tests.fakes import bearer

PRIYA = bearer("priya-token")
START = datetime(2026, 10, 19, 8, 0, tzinfo=UTC)


@pytest.fixture()
def api(client, db_session, fake_verify, monkeypatch):
    client.on_day = lambda n: monkeypatch.setattr("utils.dates.utc_now", lambda: START + timedelta(days=n))
    client.on_day(0)
    client.get("/api/v1/users/me", headers=PRIYA)
    db_session.add(Subject(id="dbms", user_id=db_session.scalar(select(User)).id, name="DBMS"))
    db_session.commit()
    return client


def add(db, record):
    db.add(record)
    db.commit()
    return record.id


def new_assignment(db, title="ER diagram"):
    return add(db, Assignment(subject_id="dbms", title=title, due_date=START.date()))


def new_session(db):
    return add(db, StudySession(subject_id="dbms", scheduled_date=START.date(), duration_minutes=30))


def complete(api, kind, item_id):
    response = api.post(f"/api/v1/{kind}/{item_id}/complete", headers=PRIYA)
    assert response.status_code == 200
    return response.json()["reward"]


def rewards(api):
    return api.get("/api/v1/rewards", headers=PRIYA).json()


def test_an_assignment_earns_20_xp_once(api, db_session):
    item = new_assignment(db_session)
    assert complete(api, "assignments", item) == {"xp_awarded": 20, "new_badges": ["First Step"]}
    assert complete(api, "assignments", item) == {"xp_awarded": 0, "new_badges": []}
    assert (rewards(api)["xp_total"], rewards(api)["current_streak"]) == (20, 1)


def test_a_study_session_earns_10_xp_once(api, db_session):
    item = new_session(db_session)
    assert complete(api, "planner/sessions", item)["xp_awarded"] == 10
    assert complete(api, "planner/sessions", item)["xp_awarded"] == 0
    assert rewards(api)["xp_total"] == 10


def test_seven_days_in_a_row_unlock_the_streak_badge(api, db_session):
    unlocked = []
    for day in range(7):
        api.on_day(day)
        unlocked.append(complete(api, "assignments", new_assignment(db_session, f"day {day}"))["new_badges"])
    assert unlocked == [["First Step"], [], [], [], [], [], ["7-Day Streak"]]
    assert (rewards(api)["current_streak"], rewards(api)["level"]) == (7, 2)
    api.on_day(8)  # day 7 was missed
    assert rewards(api)["current_streak"] == 0


def test_if_the_reward_fails_the_assignment_stays_pending(api, db_session, monkeypatch):
    item = new_assignment(db_session)

    def fail(*args):
        raise RuntimeError("database went away")

    monkeypatch.setattr("api.gamification.gamification_service.check_badges", fail)
    with pytest.raises(RuntimeError):
        api.post(f"/api/v1/assignments/{item}/complete", headers=PRIYA)
    monkeypatch.undo()
    db_session.expire_all()
    assert db_session.get(Assignment, item).status == "pending"


def test_missing_or_deleting_work_earns_nothing(api, db_session):
    api.post(f"/api/v1/planner/sessions/{new_session(db_session)}/missed", headers=PRIYA)
    api.delete(f"/api/v1/assignments/{new_assignment(db_session)}", headers=PRIYA)
    assert (rewards(api)["xp_total"], rewards(api)["current_streak"]) == (0, 0)
