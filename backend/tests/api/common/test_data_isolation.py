"""TEST-01: one student can never see or change another's data (US-043, ADR-011).

Every address that contains a record's id is found in the API's own description, so an endpoint
added later is tested too, or fails test_every_address_with_an_id_is_covered.
"""
from datetime import date, time

import pytest
from sqlalchemy import select

from app.main import app
from db.database import Base
from db.models import Assignment, Attendance, ClassSchedule, Note, QuizAttempt, StudySession, Subject, User
from tests.fakes import bearer

PRIYA = bearer("priya-token")
ARJUN = bearer("arjun-token")
DAY = date(2026, 10, 19)

# The name of the id in an address, and the id of Priya's record.
RECORDS = {
    "subject_id": "priya-subject",
    "assignment_id": "priya-assignment",
    "record_id": "priya-attendance",
    "session_id": "priya-session",
    "note_id": "priya-note",
    "slot_id": "priya-slot",
}
# Valid bodies, so that a request is refused for its owner and not for its content.
BODIES = {
    ("patch", "/api/v1/attendance/{record_id}"): {"present": False},
    ("patch", "/api/v1/notes/{note_id}"): {"title": "Mine now"},
    ("post", "/api/v1/notes/{note_id}/quiz/attempts"): {"answers": [0] * 8},
}


def addresses_with_ids():
    for path, methods in app.openapi()["paths"].items():
        for method in methods:
            if "{" in path:
                yield method, path


def snapshot(db):
    db.expire_all()
    return {t.name: sorted(map(repr, db.execute(select(t)))) for t in Base.metadata.sorted_tables if t.name != "users"}


@pytest.fixture()
def api(client, db_session, fake_verify, fake_ai):
    for headers in (PRIYA, ARJUN):
        client.get("/api/v1/users/me", headers=headers)
    priya = db_session.scalar(select(User).where(User.firebase_uid == "student-123"))
    db_session.add(Subject(id="priya-subject", user_id=priya.id, name="DBMS", exam_date=DAY))
    db_session.flush()
    mine = {"subject_id": "priya-subject"}
    db_session.add_all([
        Assignment(id="priya-assignment", title="ER diagram", due_date=DAY, **mine),
        Attendance(id="priya-attendance", date=DAY, present=True, **mine),
        StudySession(id="priya-session", scheduled_date=DAY, duration_minutes=30, **mine),
        ClassSchedule(id="priya-slot", weekday=0, start_time=time(9), end_time=time(10), **mine),
        Note(id="priya-note", title="Joins", extracted_text="text", ai_summary="- text", **mine),
    ])
    db_session.flush()
    db_session.add(QuizAttempt(note_id="priya-note", score=5, total=8))
    db_session.commit()
    return client


def test_every_address_with_an_id_is_covered():
    unknown = [p for _, p in addresses_with_ids() if not any(f"{{{name}}}" in p for name in RECORDS)]
    assert unknown == [], "add the new record to RECORDS"
    covered = " ".join(p for _, p in addresses_with_ids())
    assert all(f"{{{name}}}" in covered for name in RECORDS)


@pytest.mark.parametrize(("method", "path"), list(addresses_with_ids()))
def test_another_students_record_is_not_found_and_not_changed(api, db_session, fake_ai, method, path):
    before = snapshot(db_session)
    url = path.format(**RECORDS)
    body = BODIES.get((method, path), {} if method == "patch" else None)
    response = api.request(method, url, json=body, headers=ARJUN)
    assert response.status_code == 404, f"{method} {path} answered {response.status_code}: {response.text}"
    assert "DBMS" not in response.text and "Joins" not in response.text
    assert snapshot(db_session) == before
    assert fake_ai.prompts == []


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("/assignments", {"title": "x", "due_date": "2099-01-01"}),
        ("/attendance", {"date": "2026-10-19", "present": True}),
        ("/timetable", {"weekday": 1, "start_time": "09:00", "end_time": "10:00"}),
        ("/planner/generate", {"daily_hours": 2}),
    ],
)
def test_nothing_can_be_added_to_another_students_subject(api, db_session, path, body):
    before = snapshot(db_session)
    body = body | {"subject_id": "priya-subject", "subject_ids": ["priya-subject"]}
    assert api.post(f"/api/v1{path}", json=body, headers=ARJUN).status_code == 404
    assert snapshot(db_session) == before


@pytest.mark.parametrize(
    "path",
    [
        "/subjects", "/assignments", "/attendance/summary", "/timetable", "/notes",
        "/planner/sessions", "/planner/unmarked", "/reports/attendance", "/reports/assignments", "/reports/notes",
    ],
)
def test_lists_hold_only_the_students_own_records(api, path):
    assert api.get(f"/api/v1{path}", headers=PRIYA).json() != []
    assert api.get(f"/api/v1{path}", headers=ARJUN).json() == []
