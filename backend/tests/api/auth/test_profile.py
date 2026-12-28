"""AUTH-09: read and change the profile, delete the account (US-003, US-011, ADR-020, ADR-023)."""
from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select

from db.database import Base
from db.models import User
from tests.fakes import bearer

ME = "/api/v1/users/me"
PRIYA = bearer("priya-token")
ARJUN = bearer("arjun-token")


@pytest.fixture()
def api(client, db_session, fake_verify):
    return client


def patch(api, **body):
    return api.patch(ME, json=body, headers=PRIYA)


def test_a_new_students_profile(api):
    assert api.get(ME, headers=PRIYA).json() == {
        "name": "Priya Sharma", "email": "priya@example.com", "daily_study_hours": None, "time_zone": "UTC",
    }


def test_changes_are_saved_and_other_fields_are_left_alone(api):
    assert patch(api, name="  Priya S  ").json()["name"] == "Priya S"
    assert patch(api, daily_study_hours=2.5, time_zone="Asia/Kolkata").status_code == 200
    profile = api.get(ME, headers=PRIYA).json()
    assert (profile["name"], profile["daily_study_hours"], profile["time_zone"]) == ("Priya S", 2.5, "Asia/Kolkata")


@pytest.mark.parametrize(
    "body",
    [
        {"name": ""},
        {"name": "   "},
        {"name": "x" * 101},
        {"name": None},
        {"daily_study_hours": 0},
        {"daily_study_hours": 13},
        {"daily_study_hours": 1.25},
        {"daily_study_hours": None},
        {"time_zone": "Mars/Olympus"},
        {"time_zone": "Asia"},
        {"time_zone": "../etc/passwd"},
        {"time_zone": ""},
    ],
)
def test_invalid_values_return_422_and_change_nothing(api, body):
    before = api.get(ME, headers=PRIYA).json()
    assert patch(api, **body).status_code == 422
    assert api.get(ME, headers=PRIYA).json() == before


@pytest.mark.parametrize("hours", [0.5, 12])
def test_the_study_hour_limits_are_allowed(api, hours):
    assert patch(api, daily_study_hours=hours).status_code == 200


def test_the_email_cannot_be_changed(api):
    patch(api, email="someone@example.com")
    assert api.get(ME, headers=PRIYA).json()["email"] == "priya@example.com"


def test_deleting_the_account_leaves_no_rows_and_spares_other_students(api, db_session):
    api.get(ME, headers=ARJUN)
    subject_id = api.post("/api/v1/subjects", json={"name": "DBMS"}, headers=PRIYA).json()["id"]
    today = datetime.now(UTC).date().isoformat()
    api.post("/api/v1/assignments", json={"title": "t", "subject_id": subject_id, "due_date": today}, headers=PRIYA)
    api.post("/api/v1/attendance", json={"subject_id": subject_id, "date": today, "present": True}, headers=PRIYA)

    assert api.delete(ME, headers=PRIYA).status_code == 204

    counts = {t.name: db_session.scalar(select(func.count()).select_from(t)) for t in Base.metadata.sorted_tables}
    # Only Arjun's own two rows are left. test_database.py proves the cascade for every table.
    assert {name: n for name, n in counts.items() if n} == {"users": 1, "gamification_records": 1}
    assert db_session.scalar(select(User.name)) == "Arjun"


def test_signing_in_again_starts_with_no_data(api):
    patch(api, name="Changed", daily_study_hours=3)
    api.post("/api/v1/subjects", json={"name": "DBMS"}, headers=PRIYA)
    api.delete(ME, headers=PRIYA)
    profile = api.get(ME, headers=PRIYA).json()
    assert (profile["name"], profile["daily_study_hours"]) == ("Priya Sharma", None)
    assert api.get("/api/v1/subjects", headers=PRIYA).json() == []
