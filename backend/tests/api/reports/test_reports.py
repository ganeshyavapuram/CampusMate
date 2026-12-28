"""REP-01: every report against one fixed set of data (US-039 to US-042, ADR-029)."""
import csv
import io
from datetime import UTC, date, datetime

import pytest
from sqlalchemy import select

from db.models import Assignment, Attendance, Note, QuizAttempt, StudySession, Subject, User
from tests.fakes import bearer

REPORTS = "/api/v1/reports"
PRIYA = bearer("priya-token")
ARJUN = bearer("arjun-token")


def oct(day):
    return date(2026, 10, day)


@pytest.fixture()
def api(client, db_session, fake_verify, monkeypatch):
    """Today is Wednesday 21 October 2026; its week runs from the 19th to the 25th."""
    monkeypatch.setattr("utils.dates.utc_now", lambda: datetime(2026, 10, 21, 8, 0, tzinfo=UTC))
    for headers in (PRIYA, ARJUN):
        client.get("/api/v1/users/me", headers=headers)
    ids = {u.name: u.id for u in db_session.scalars(select(User))}
    db_session.add_all([
        Subject(id="dbms", user_id=ids["Priya Sharma"], name="DBMS"),
        Subject(id="maths", user_id=ids["Priya Sharma"], name="Maths"),
        Subject(id="java", user_id=ids["Arjun"], name="Java"),
    ])
    db_session.flush()

    def study(subject, day, minutes, status):
        return StudySession(subject_id=subject, scheduled_date=oct(day), duration_minutes=minutes, status=status)

    def work(subject, day, status):
        return Assignment(subject_id=subject, title="work", due_date=oct(day), status=status)

    db_session.add_all([
        study("dbms", 18, 500, "completed"),  # the Sunday before
        study("dbms", 19, 60, "completed"),
        study("dbms", 20, 30, "missed"),
        study("dbms", 25, 45, "completed"),
        study("dbms", 25, 40, "planned"),
        study("dbms", 26, 500, "completed"),  # the Monday after
        study("java", 20, 90, "completed"),
        work("dbms", 18, "pending"),
        work("dbms", 19, "completed"),
        work("dbms", 20, "pending"),
        work("maths", 21, "pending"),  # due today, so not overdue
        work("java", 21, "completed"),
        *(Attendance(subject_id="dbms", date=oct(day), present=day != 1) for day in range(1, 5)),
        Attendance(subject_id="maths", date=oct(1), present=False),
        Note(id="n1", subject_id="dbms", title="=Joins", ai_summary="- " + "é" * 300, uploaded_at=at(20, 9)),
        Note(id="n2", subject_id="maths", title="Limits", uploaded_at=at(20, 20)),
        Note(id="n3", subject_id="java", title="Classes", uploaded_at=at(20, 9)),
    ])
    db_session.flush()
    db_session.add_all(QuizAttempt(note_id="n1", score=score, total=8) for score in (3, 7, 5))
    db_session.commit()
    return client


def at(day, hour):
    return datetime(2026, 10, day, hour, 0, tzinfo=UTC)


def report(api, path, headers=PRIYA):
    response = api.get(f"{REPORTS}/{path}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def rows(api, path):
    response = api.get(f"{REPORTS}/{path}", headers=PRIYA)
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert ".csv" in response.headers["content-disposition"]
    assert response.content.startswith(b"\xef\xbb\xbf")
    return list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))


WEEK = {
    "week_start": "2026-10-19",
    "week_end": "2026-10-25",
    "subjects": [
        {"subject_name": "DBMS", "minutes_completed": 105, "sessions_completed": 2, "sessions_planned": 4},
        {"subject_name": "Maths", "minutes_completed": 0, "sessions_completed": 0, "sessions_planned": 0},
    ],
    "assignments_due": 3,
    "assignments_completed": 1,
    "assignments_completed_percent": 33.3,
}


@pytest.mark.parametrize("query", ["", "?week_start=2026-10-19", "?week_start=2026-10-25"])
def test_weekly_report(api, query):
    assert report(api, f"weekly{query}") == WEEK


def test_a_week_without_assignments_has_no_percentage(api):
    empty = report(api, "weekly?week_start=2026-11-02")
    assert (empty["assignments_due"], empty["assignments_completed_percent"]) == (0, None)


def test_attendance_report_matches_the_attendance_screen(api):
    figures = report(api, "attendance")
    assert figures[0] == {
        "subject_name": "DBMS", "held": 4, "attended": 3, "percentage": 75.0, "status": "At risk",
    }
    assert figures[1]["status"] == "Below 75%"
    screen = api.get("/api/v1/attendance/summary", headers=PRIYA).json()
    assert [(f["held"], f["attended"], f["percentage"]) for f in figures] == [
        (s["total"], s["attended"], s["percentage"]) for s in screen
    ]


def test_assignments_report(api):
    dbms = {"subject_name": "DBMS", "pending": 2, "completed": 1, "overdue": 2}
    maths = {"subject_name": "Maths", "pending": 1, "completed": 0, "overdue": 0}
    assert report(api, "assignments") == [dbms, maths]
    assert report(api, "assignments?subject_id=maths") == [maths]


def test_notes_report(api):
    newest, joins = report(api, "notes")
    assert (newest["title"], newest["summary_start"], newest["best_score"]) == ("Limits", None, None)
    assert joins["summary_start"] == "- " + "é" * 198
    assert (joins["best_score"], joins["best_total"]) == (7, 8)
    assert [n["title"] for n in report(api, "notes?subject_id=dbms")] == ["=Joins"]


def test_csv_holds_the_same_figures(api):
    assert ["DBMS", "105", "2", "4"] in rows(api, "weekly?format=csv")
    assert rows(api, "weekly?format=csv")[-1] == ["3", "1", "33.3"]
    assert rows(api, "attendance?format=csv")[1] == ["DBMS", "4", "3", "75.0", "At risk"]
    assert rows(api, "assignments?format=csv")[1:] == [["DBMS", "2", "1", "2"], ["Maths", "1", "0", "0"]]
    assert rows(api, "notes?format=csv")[2][4] == "7 out of 8"


def test_csv_text_cannot_run_as_a_spreadsheet_formula(api):
    note = rows(api, "notes?format=csv")[2]
    assert note[1] == "'=Joins" and note[3].startswith("'- ")


def test_csv_dates_are_the_students_own(api, db_session):
    api.patch("/api/v1/users/me", json={"time_zone": "Asia/Kolkata"}, headers=PRIYA)
    assert rows(api, "notes?format=csv")[1][2] == "2026-10-21"  # 20:00 UTC on the 20th is 01:30 in India


def test_students_only_see_their_own_figures(api):
    assert [s["subject_name"] for s in report(api, "weekly", ARJUN)["subjects"]] == ["Java"]
    assert report(api, "weekly", ARJUN)["assignments_due"] == 1
    for path in ("attendance", "assignments", "notes"):
        assert [r["subject_name"] for r in report(api, path, ARJUN)] == ["Java"]
    for path in ("assignments", "notes"):
        assert api.get(f"{REPORTS}/{path}?subject_id=dbms", headers=ARJUN).status_code == 404


def test_an_unknown_format_is_rejected(api):
    assert api.get(f"{REPORTS}/weekly?format=pdf", headers=PRIYA).status_code == 422
