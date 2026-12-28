"""ASGN-01: add and list assignments (US-024, US-043, ADR-011)."""
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import func, select

from api.assignments.assignments_schemas import AssignmentCreate
from api.assignments.assignments_service import create_assignment
from core.exceptions import RuleViolationError
from db.models import Assignment, Subject, User
from tests.fakes import bearer

ASSIGNMENTS = "/api/v1/assignments"
PRIYA = bearer("priya-token")
ARJUN = bearer("arjun-token")
TODAY = datetime.now(UTC).date()  # new students are on UTC until their time zone is saved


def day(offset: int) -> str:
    return (TODAY + timedelta(days=offset)).isoformat()


@pytest.fixture()
def api(client, db_session, fake_verify):
    return client


def add_subject(api, name="DBMS", headers=PRIYA) -> str:
    return api.post("/api/v1/subjects", json={"name": name}, headers=headers).json()["id"]


def add(api, subject_id, headers=PRIYA, **body):
    body = {"title": "ER diagram", "due_date": day(3), **body}
    return api.post(ASSIGNMENTS, json={"subject_id": subject_id, **body}, headers=headers)


def titles(api, query="", headers=PRIYA):
    return [a["title"] for a in api.get(ASSIGNMENTS + query, headers=headers).json()]


def test_a_new_assignment_is_pending_and_listed(api):
    subject_id = add_subject(api)
    created = add(api, subject_id, description="  Chapter 3  ")
    assert created.status_code == 201
    body = created.json()
    assert body["status"] == "pending"
    assert body["subject_name"] == "DBMS"
    assert body["description"] == "Chapter 3"
    assert body["completed_at"] is None
    assert api.get(ASSIGNMENTS, headers=PRIYA).json() == [body]


def test_a_past_due_date_returns_a_readable_422_and_saves_nothing(api, db_session):
    response = add(api, add_subject(api), due_date=day(-1))
    assert response.status_code == 422
    assert response.json()["detail"] == "The due date can't be in the past."
    assert db_session.scalar(select(func.count()).select_from(Assignment)) == 0


def test_due_today_is_accepted(api):
    assert add(api, add_subject(api), due_date=day(0)).status_code == 201


def test_the_earliest_due_date_comes_first(api):
    subject_id = add_subject(api)
    for title, offset in [("later", 9), ("soonest", 1), ("middle", 5)]:
        add(api, subject_id, title=title, due_date=day(offset))
    assert titles(api) == ["soonest", "middle", "later"]


def test_another_students_subject_returns_404(api):
    arjuns = add_subject(api, "Java", ARJUN)
    assert add(api, arjuns).status_code == 404
    assert titles(api, headers=ARJUN) == []


def test_each_student_sees_only_their_own(api):
    add(api, add_subject(api), title="mine")
    add(api, add_subject(api, "Java", ARJUN), ARJUN, title="his")
    assert titles(api) == ["mine"]
    assert titles(api, headers=ARJUN) == ["his"]


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ({"title": "x" * 150}, 201),
        ({"title": "x" * 151}, 422),
        ({"title": "   "}, 422),
        ({"description": "x" * 500}, 201),
        ({"description": "x" * 501}, 422),
    ],
)
def test_length_limits(api, body, expected):
    assert add(api, add_subject(api), **body).status_code == expected


def test_the_status_filter(api, db_session):
    subject_id = add_subject(api)
    add(api, subject_id, title="open")
    done_id = add(api, subject_id, title="done").json()["id"]
    db_session.get(Assignment, done_id).status = "completed"
    db_session.commit()
    assert titles(api, "?status=pending") == ["open"]
    assert titles(api, "?status=completed") == ["done"]
    assert api.get(ASSIGNMENTS + "?status=late", headers=PRIYA).status_code == 422


def test_today_is_the_students_own_day(db_session):
    """At 20:00 UTC on the 18th it is already the 19th in India, so the 18th is in the past there."""
    user = User(firebase_uid="u", name="Priya", email="p@example.com", time_zone="Asia/Kolkata")
    db_session.add(user)
    db_session.flush()
    subject = Subject(user_id=user.id, name="DBMS")
    db_session.add(subject)
    db_session.flush()
    now = datetime(2026, 10, 18, 20, 0, tzinfo=UTC)

    def due(on: date):
        return create_assignment(db_session, user, AssignmentCreate(title="t", subject_id=subject.id, due_date=on), now)

    with pytest.raises(RuleViolationError):
        due(date(2026, 10, 18))
    assert due(date(2026, 10, 19)).status == "pending"
