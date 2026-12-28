"""ASGN-01 and ASGN-02: add, list, edit, complete and delete assignments (US-024 to US-026, ADR-011)."""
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


# --- ASGN-02 --------------------------------------------------------------------------------


def patch(api, assignment_id, headers=PRIYA, **body):
    return api.patch(f"{ASSIGNMENTS}/{assignment_id}", json=body, headers=headers)


def complete(api, assignment_id, headers=PRIYA):
    return api.post(f"{ASSIGNMENTS}/{assignment_id}/complete", headers=headers)


def test_completing_removes_it_from_the_pending_list(api):
    assignment_id = add(api, add_subject(api)).json()["id"]
    done = complete(api, assignment_id)
    assert done.status_code == 200
    assert done.json()["status"] == "completed"
    assert done.json()["completed_at"] is not None
    assert titles(api, "?status=pending") == []


def test_completing_twice_changes_nothing(api):
    assignment_id = add(api, add_subject(api)).json()["id"]
    first = complete(api, assignment_id).json()
    second = complete(api, assignment_id)
    assert second.status_code == 200
    assert second.json()["completed_at"][:19] == first["completed_at"][:19]


def test_editing_shows_in_the_next_get(api):
    java = add_subject(api, "Java")
    assignment_id = add(api, add_subject(api), description="old").json()["id"]
    response = patch(api, assignment_id, title="Normalisation", due_date=day(7), subject_id=java, description=None)
    assert response.status_code == 200
    [listed] = api.get(ASSIGNMENTS, headers=PRIYA).json()
    assert (listed["title"], listed["due_date"], listed["subject_name"], listed["description"]) == (
        "Normalisation", day(7), "Java", None,
    )


def test_an_overdue_assignment_can_be_renamed_but_not_moved_to_another_past_date(api, db_session):
    assignment_id = add(api, add_subject(api)).json()["id"]
    db_session.get(Assignment, assignment_id).due_date = TODAY - timedelta(days=2)
    db_session.commit()
    assert patch(api, assignment_id, title="Renamed", due_date=day(-2)).status_code == 200
    moved = patch(api, assignment_id, due_date=day(-1))
    assert moved.status_code == 422
    assert "past" in moved.json()["detail"]


def test_a_completed_assignment_must_be_reopened_before_editing(api):
    assignment_id = add(api, add_subject(api)).json()["id"]
    complete(api, assignment_id)
    assert patch(api, assignment_id, title="New").status_code == 409


@pytest.mark.parametrize("field", ["title", "subject_id", "due_date"])
def test_required_fields_cannot_be_cleared(api, field):
    assignment_id = add(api, add_subject(api)).json()["id"]
    assert patch(api, assignment_id, **{field: None}).status_code == 422


def test_it_cannot_be_moved_to_another_students_subject(api):
    assignment_id = add(api, add_subject(api)).json()["id"]
    assert patch(api, assignment_id, subject_id=add_subject(api, "Java", ARJUN)).status_code == 404


def test_a_deleted_assignment_never_appears_again(api):
    assignment_id = add(api, add_subject(api)).json()["id"]
    assert api.delete(f"{ASSIGNMENTS}/{assignment_id}", headers=PRIYA).status_code == 204
    assert titles(api) == []
    assert api.delete(f"{ASSIGNMENTS}/{assignment_id}", headers=PRIYA).status_code == 404


def test_another_student_cannot_complete_edit_or_delete_mine(api):
    assignment_id = add(api, add_subject(api)).json()["id"]
    assert complete(api, assignment_id, ARJUN).status_code == 404
    assert patch(api, assignment_id, ARJUN, title="hacked").status_code == 404
    assert api.delete(f"{ASSIGNMENTS}/{assignment_id}", headers=ARJUN).status_code == 404
    [mine] = api.get(ASSIGNMENTS, headers=PRIYA).json()
    assert (mine["title"], mine["status"]) == ("ER diagram", "pending")


@pytest.mark.parametrize(("offset", "expected"), [(-1, "overdue"), (0, "soon"), (1, "soon"), (2, None)])
def test_only_pending_assignments_are_due_soon_or_overdue(api, db_session, offset, expected):
    created = add(api, add_subject(api)).json()
    db_session.get(Assignment, created["id"]).due_date = TODAY + timedelta(days=offset)
    db_session.commit()
    listed = api.get(ASSIGNMENTS, headers=PRIYA).json()[0]
    assert (listed["is_due_soon"], listed["is_overdue"]) == (expected == "soon", expected == "overdue")
    api.post(f"{ASSIGNMENTS}/{created['id']}/complete", headers=PRIYA)
    listed = api.get(ASSIGNMENTS, headers=PRIYA).json()[0]
    assert (listed["is_due_soon"], listed["is_overdue"]) == (False, False)


def test_reopening_puts_it_back_without_changing_xp(api):
    url = f"{ASSIGNMENTS}/{add(api, add_subject(api)).json()['id']}"
    assert api.post(f"{url}/complete", headers=PRIYA).json()["reward"]["xp_awarded"] == 20
    reopened = api.post(f"{url}/reopen", headers=PRIYA).json()
    assert (reopened["status"], reopened["completed_at"]) == ("pending", None)
    assert api.post(f"{url}/reopen", headers=PRIYA).json() == reopened
    assert api.post(f"{url}/complete", headers=PRIYA).json()["reward"]["xp_awarded"] == 0
    assert api.get("/api/v1/rewards", headers=PRIYA).json()["xp_total"] == 20
