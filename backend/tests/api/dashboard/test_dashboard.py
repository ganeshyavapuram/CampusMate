"""DASH-02: the dashboard summary (US-008, US-006, US-033)."""
from datetime import UTC, datetime, time, timedelta

import pytest

from db.models import Assignment, Attendance, ClassSchedule, StudySession, Subject
from tests.fakes import bearer

DASHBOARD = "/api/v1/dashboard"
PRIYA = bearer("priya-token")
ARJUN = bearer("arjun-token")
TODAY = datetime.now(UTC).date()


def day(offset):
    return TODAY + timedelta(days=offset)


@pytest.fixture()
def api(client, db_session, fake_verify):
    return client


def test_a_new_student_gets_empty_sections_and_zeros(api):
    response = api.get(DASHBOARD, headers=PRIYA)
    assert response.status_code == 200
    body = response.json()
    for section in ("todays_classes", "todays_sessions", "pending_assignments", "upcoming_exams", "attendance"):
        assert body[section] == []
    assert (body["rewards"]["xp_total"], body["rewards"]["level"], body["rewards"]["current_streak"]) == (0, 1, 0)


def test_each_section_holds_the_right_records(api, db_session):
    java_id = api.post("/api/v1/subjects", json={"name": "Java"}, headers=PRIYA).json()["id"]
    java = db_session.get(Subject, java_id)
    java.exam_date = day(-1)  # already over
    others = [
        Subject(user_id=java.user_id, name=name, exam_date=day(offset))
        for name, offset in [("DBMS", 9), ("Maths", 0), ("Networks", 4)]
    ]
    db_session.add_all(others)
    db_session.flush()
    db_session.add_all([
        ClassSchedule(subject_id=java_id, weekday=TODAY.weekday(), start_time=time(9), end_time=time(10)),
        ClassSchedule(subject_id=java_id, weekday=day(1).weekday(), start_time=time(9), end_time=time(10)),
        StudySession(subject_id=java_id, scheduled_date=TODAY, duration_minutes=45),
        StudySession(subject_id=java_id, scheduled_date=TODAY, duration_minutes=30, status="completed"),
        StudySession(subject_id=java_id, scheduled_date=day(1), duration_minutes=30),
        Assignment(subject_id=java_id, title="later", due_date=day(6)),
        Assignment(subject_id=java_id, title="sooner", due_date=day(2)),
        Assignment(subject_id=java_id, title="done", due_date=day(1), status="completed"),
        Attendance(subject_id=java_id, date=TODAY, present=False),
    ])
    db_session.commit()

    body = api.get(DASHBOARD, headers=PRIYA).json()
    assert [c["subject_name"] for c in body["todays_classes"]] == ["Java"]
    assert [s["duration_minutes"] for s in body["todays_sessions"]] == [45]
    assert [a["title"] for a in body["pending_assignments"]] == ["sooner", "later"]
    assert [(e["subject_name"], e["days_left"]) for e in body["upcoming_exams"]] == [
        ("Maths", 0), ("Networks", 4), ("DBMS", 9),
    ]
    assert {a["subject_name"]: a["status"] for a in body["attendance"]}["Java"] == "below"

    stranger = api.get(DASHBOARD, headers=ARJUN).json()
    assert stranger["name"] == "Arjun"
    assert not any(stranger[s] for s in ("todays_classes", "todays_sessions", "pending_assignments", "attendance"))
