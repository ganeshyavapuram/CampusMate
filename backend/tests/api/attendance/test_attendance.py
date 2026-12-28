"""ATT-03 and ATT-05: log, summarise, correct and delete attendance (US-030 to US-033, US-043)."""
from datetime import UTC, datetime, time, timedelta

import pytest
from sqlalchemy import select

from db.models import Attendance, ClassSchedule
from tests.fakes import bearer

ATTENDANCE = "/api/v1/attendance"
PRIYA = bearer("priya-token")
ARJUN = bearer("arjun-token")
TODAY = datetime.now(UTC).date()


@pytest.fixture()
def api(client, db_session, fake_verify):
    return client


def add_subject(api, name="DBMS", headers=PRIYA) -> str:
    return api.post("/api/v1/subjects", json={"name": name}, headers=headers).json()["id"]


def log(api, subject_id, days_ago=0, present=True, headers=PRIYA):
    day = (TODAY - timedelta(days=days_ago)).isoformat()
    return api.post(ATTENDANCE, json={"subject_id": subject_id, "date": day, "present": present}, headers=headers)


def fill(db_session, subject_id, attended, total):
    db_session.add_all(
        Attendance(subject_id=subject_id, date=TODAY - timedelta(days=i), present=i < attended) for i in range(total)
    )
    db_session.commit()


def summary(api, headers=PRIYA):
    return api.get(f"{ATTENDANCE}/summary", headers=headers).json()


def test_logging_a_class_returns_the_record_and_new_summary(api):
    response = log(api, add_subject(api))
    assert response.status_code == 201
    body = response.json()
    assert body["record"]["present"] is True and body["record"]["date"] == TODAY.isoformat()
    assert (body["summary"]["attended"], body["summary"]["total"], body["summary"]["percentage"]) == (1, 1, 100.0)


def test_a_repeated_date_returns_409_and_keeps_the_first_record(api, db_session):
    dbms = add_subject(api)
    log(api, dbms, present=True)
    again = log(api, dbms, present=False)
    assert again.status_code == 409
    assert "already logged DBMS" in again.json()["detail"]
    assert [r.present for r in db_session.scalars(select(Attendance))] == [True]


def test_a_future_date_returns_422(api):
    response = log(api, add_subject(api), days_ago=-1)
    assert response.status_code == 422
    assert "future" in response.json()["detail"]


def test_the_summary_shows_70_8_for_17_of_24(api, db_session):
    dbms = add_subject(api)
    fill(db_session, dbms, 17, 24)
    [row] = summary(api)
    assert (row["attended"], row["total"], row["percentage"]) == (17, 24, 70.8)
    assert (row["classes_needed"], row["status"], row["needs_warning"]) == (4, "below", True)


def test_18_of_24_is_at_risk(api, db_session):
    fill(db_session, add_subject(api), 18, 24)
    [row] = summary(api)
    assert (row["percentage"], row["classes_can_miss"], row["status"]) == (75.0, 0, "at_risk")


def test_a_subject_with_nothing_logged_is_listed_without_a_percentage(api):
    add_subject(api)
    [row] = summary(api)
    assert (row["total"], row["percentage"], row["status"], row["needs_warning"]) == (0, None, "none", False)


def test_the_timetable_only_adds_the_next_class_date(api, db_session):
    """Predicted classes never count towards the percentage (US-007)."""
    dbms = add_subject(api)
    log(api, dbms)
    before = summary(api)[0]
    db_session.add(ClassSchedule(subject_id=dbms, weekday=TODAY.weekday(), start_time=time(0), end_time=time(1)))
    db_session.commit()
    after = summary(api)[0]
    assert before.pop("next_class_date") is None
    assert after.pop("next_class_date") == (TODAY + timedelta(days=7)).isoformat()
    assert before == after


def test_other_students_subjects_are_out_of_reach(api):
    dbms = add_subject(api)
    assert log(api, dbms, headers=ARJUN).status_code == 404
    log(api, dbms)
    assert summary(api, ARJUN) == []


# --- ATT-05 ---------------------------------------------------------------------------------


def records(api, subject_id, headers=PRIYA):
    return api.get(ATTENDANCE, params={"subject_id": subject_id}, headers=headers)


def test_the_history_is_newest_first(api):
    dbms = add_subject(api)
    for days_ago in (3, 0, 5):
        log(api, dbms, days_ago)
    dates = [r["date"] for r in records(api, dbms).json()]
    assert dates == sorted(dates, reverse=True) and len(dates) == 3


def test_switching_an_absence_to_present_turns_17_of_24_into_18(api, db_session):
    dbms = add_subject(api)
    fill(db_session, dbms, 17, 24)
    absent = next(r for r in records(api, dbms).json() if not r["present"])
    response = api.patch(f"{ATTENDANCE}/{absent['id']}", json={"present": True}, headers=PRIYA)
    assert response.status_code == 200
    changed = response.json()["summary"]
    assert (changed["attended"], changed["total"], changed["status"]) == (18, 24, "at_risk")


def test_deleting_a_record_lowers_the_total_by_one(api, db_session):
    dbms = add_subject(api)
    fill(db_session, dbms, 17, 24)
    record_id = records(api, dbms).json()[0]["id"]
    response = api.delete(f"{ATTENDANCE}/{record_id}", headers=PRIYA)
    assert response.status_code == 200
    assert response.json()["total"] == 23
    assert api.delete(f"{ATTENDANCE}/{record_id}", headers=PRIYA).status_code == 404


def test_another_student_cannot_read_or_change_my_records(api):
    dbms = add_subject(api)
    record_id = log(api, dbms).json()["record"]["id"]
    assert records(api, dbms, ARJUN).status_code == 404
    assert api.patch(f"{ATTENDANCE}/{record_id}", json={"present": False}, headers=ARJUN).status_code == 404
    assert api.delete(f"{ATTENDANCE}/{record_id}", headers=ARJUN).status_code == 404
    assert records(api, dbms).json()[0]["present"] is True
