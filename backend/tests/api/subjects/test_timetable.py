"""SUBJ-05: the weekly class timetable (US-007, ADR-020)."""
from datetime import UTC, date, datetime, time

import pytest

import utils.dates
from db.models import ClassSchedule, Subject, User
from db.timetable import next_class_dates
from tests.fakes import bearer

TIMETABLE = "/api/v1/timetable"
PRIYA = bearer("priya-token")
ARJUN = bearer("arjun-token")
MONDAY = datetime(2026, 10, 19, 8, 0, tzinfo=UTC)


@pytest.fixture()
def api(client, db_session, fake_verify):
    return client


def add_subject(api, name="DBMS", headers=PRIYA) -> str:
    return api.post("/api/v1/subjects", json={"name": name}, headers=headers).json()["id"]


def add(api, subject_id, weekday=0, start="18:00", end="19:00", headers=PRIYA):
    body = {"subject_id": subject_id, "weekday": weekday, "start_time": start, "end_time": end}
    return api.post(TIMETABLE, json=body, headers=headers)


def test_a_class_is_saved_and_listed(api):
    created = add(api, add_subject(api))
    assert created.status_code == 201
    body = created.json()
    assert (body["subject_name"], body["weekday"], body["start_time"], body["end_time"]) == ("DBMS", 0, "18:00", "19:00")
    assert api.get(TIMETABLE, headers=PRIYA).json() == [body]


@pytest.mark.parametrize(("start", "end"), [("18:00", "17:00"), ("18:00", "18:00")])
def test_the_end_must_be_after_the_start(api, start, end):
    response = add(api, add_subject(api), start=start, end=end)
    assert response.status_code == 422
    assert response.json()["detail"] == "The end time must be after the start time."


@pytest.mark.parametrize("bad", [{"weekday": 7}, {"weekday": -1}, {"start": "25:00"}, {"start": "18:00Z"}])
def test_impossible_values_return_422(api, bad):
    assert add(api, add_subject(api), **bad).status_code == 422


def test_an_overlap_returns_409_naming_the_other_class(api):
    dbms = add_subject(api)
    add(api, dbms)
    response = add(api, dbms, start="18:30", end="19:30")
    assert response.status_code == 409
    assert response.json()["detail"] == "This overlaps DBMS, 18:00 to 19:00."


@pytest.mark.parametrize(
    ("weekday", "start", "end", "expected"),
    [
        (0, "19:00", "20:00", 201),  # starts as the other ends
        (0, "17:00", "18:00", 201),  # ends as the other starts
        (1, "18:00", "19:00", 201),  # another day
        (0, "17:00", "20:00", 409),  # surrounds it
        (0, "18:15", "18:45", 409),  # inside it
    ],
)
def test_overlap_edges(api, weekday, start, end, expected):
    dbms = add_subject(api)
    add(api, dbms)
    assert add(api, dbms, weekday, start, end).status_code == expected


def test_editing_and_deleting(api):
    dbms = add_subject(api)
    slot = add(api, dbms).json()["id"]
    add(api, dbms, start="20:00", end="21:00")

    moved = api.patch(f"{TIMETABLE}/{slot}", json={"start_time": "18:30"}, headers=PRIYA)
    assert moved.status_code == 200 and moved.json()["start_time"] == "18:30"
    assert api.patch(f"{TIMETABLE}/{slot}", json={"end_time": "20:30"}, headers=PRIYA).status_code == 409
    assert api.patch(f"{TIMETABLE}/{slot}", json={"end_time": "18:00"}, headers=PRIYA).status_code == 422
    assert api.patch(f"{TIMETABLE}/{slot}", json={"weekday": None}, headers=PRIYA).status_code == 422

    assert api.delete(f"{TIMETABLE}/{slot}", headers=PRIYA).status_code == 204
    assert len(api.get(TIMETABLE, headers=PRIYA).json()) == 1


def test_other_students_classes_are_out_of_reach(api):
    slot = add(api, add_subject(api)).json()["id"]
    arjuns = add_subject(api, "Java", ARJUN)
    assert add(api, arjuns).status_code == 404
    assert api.patch(f"{TIMETABLE}/{slot}", json={"weekday": 2}, headers=ARJUN).status_code == 404
    assert api.delete(f"{TIMETABLE}/{slot}", headers=ARJUN).status_code == 404
    assert api.get(TIMETABLE, headers=ARJUN).json() == []
    assert add(api, arjuns, headers=ARJUN).status_code == 201  # Priya's class doesn't block Arjun's


def test_today_lists_only_todays_classes_in_order(api, monkeypatch):
    monkeypatch.setattr(utils.dates, "utc_now", lambda: MONDAY)
    dbms, java = add_subject(api), add_subject(api, "Java")
    add(api, dbms, 0, "18:00", "19:00")
    add(api, java, 0, "09:00", "10:00")
    add(api, java, 1, "08:00", "09:00")
    today = api.get(f"{TIMETABLE}/today", headers=PRIYA).json()
    assert [(c["subject_name"], c["start_time"]) for c in today] == [("Java", "09:00"), ("DBMS", "18:00")]


def test_today_follows_the_students_time_zone(api, db_session, monkeypatch):
    """20:00 UTC on Sunday is already Monday in India."""
    monkeypatch.setattr(utils.dates, "utc_now", lambda: datetime(2026, 10, 18, 20, 0, tzinfo=UTC))
    add(api, add_subject(api), 0)
    assert api.get(f"{TIMETABLE}/today", headers=PRIYA).json() == []
    db_session.query(User).one().time_zone = "Asia/Kolkata"
    db_session.commit()
    assert len(api.get(f"{TIMETABLE}/today", headers=PRIYA).json()) == 1


def test_the_next_class_date(db_session):
    user = User(firebase_uid="u", name="Priya", email="p@example.com")
    db_session.add(user)
    db_session.flush()
    subject = Subject(user_id=user.id, name="DBMS")
    db_session.add(subject)
    db_session.flush()
    db_session.add(ClassSchedule(subject_id=subject.id, weekday=0, start_time=time(9), end_time=time(10)))
    db_session.flush()

    def next_date(hour):
        return next_class_dates(db_session, user, MONDAY.replace(hour=hour)).get(subject.id)

    assert next_date(8) == date(2026, 10, 19)  # later today
    assert next_date(9) == date(2026, 10, 26)  # already started, so next week
    db_session.add(ClassSchedule(subject_id=subject.id, weekday=3, start_time=time(9), end_time=time(10)))
    db_session.flush()
    assert next_date(9) == date(2026, 10, 22)  # Thursday comes first
