"""SUBJ-01: add and list subjects (US-005, US-006, ADR-011)."""
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import func, select

from api.subjects.subjects_validation import exam_date_error, today_in
from db.models import Subject, User
from tests.fakes import bearer

SUBJECTS = "/api/v1/subjects"
PRIYA = bearer("priya-token")
ARJUN = bearer("arjun-token")


@pytest.fixture()
def api(client, db_session, fake_verify):
    return client


def add(api, headers=PRIYA, **body):
    return api.post(SUBJECTS, json=body, headers=headers)


# --- Definition of Done -------------------------------------------------------------------


def test_a_new_subject_appears_in_the_list(api):
    created = add(api, name="DBMS")
    assert created.status_code == 201
    body = created.json()
    assert body["name"] == "DBMS"
    assert body["is_weak_subject"] is False
    assert body["exam_date"] is None
    assert body["id"]

    listed = api.get(SUBJECTS, headers=PRIYA)
    assert listed.status_code == 200
    assert listed.json() == [body]


@pytest.mark.parametrize("name", ["", "   "])
def test_an_empty_name_returns_422(api, db_session, name):
    response = add(api, name=name)
    assert response.status_code == 422
    assert db_session.scalar(select(func.count()).select_from(Subject)) == 0


def test_a_missing_name_returns_422(api):
    assert api.post(SUBJECTS, json={}, headers=PRIYA).status_code == 422


def test_another_student_does_not_see_my_subjects(api):
    add(api, name="DBMS")
    add(api, headers=ARJUN, name="Java")

    assert [s["name"] for s in api.get(SUBJECTS, headers=PRIYA).json()] == ["DBMS"]
    assert [s["name"] for s in api.get(SUBJECTS, headers=ARJUN).json()] == ["Java"]


# --- Story rules (US-005, US-006) ---------------------------------------------------------


def test_weak_flag_and_exam_date_are_saved(api):
    exam = (date.today() + timedelta(days=30)).isoformat()
    body = add(api, name="Java", is_weak_subject=True, exam_date=exam).json()
    assert body["is_weak_subject"] is True
    assert body["exam_date"] == exam
    assert api.get(SUBJECTS, headers=PRIYA).json()[0]["exam_date"] == exam


def test_the_name_is_trimmed(api):
    assert add(api, name="  Operating Systems  ").json()["name"] == "Operating Systems"


def test_names_of_1_and_100_characters_are_accepted_and_101_is_not(api):
    assert add(api, name="C").status_code == 201
    assert add(api, name="x" * 100).status_code == 201
    assert add(api, name="y" * 101).status_code == 422


def test_a_duplicate_name_ignoring_case_returns_409_with_a_message(api):
    add(api, name="DBMS")
    response = add(api, name="dbms")
    assert response.status_code == 409
    assert response.json() == {"detail": 'You already have a subject called "dbms".'}
    assert len(api.get(SUBJECTS, headers=PRIYA).json()) == 1


def test_two_students_may_use_the_same_name(api):
    assert add(api, name="DBMS").status_code == 201
    assert add(api, headers=ARJUN, name="DBMS").status_code == 201


def test_a_past_exam_date_returns_422_with_a_message(api):
    yesterday = (date.today() - timedelta(days=2)).isoformat()
    response = add(api, name="DBMS", exam_date=yesterday)
    assert response.status_code == 422
    assert response.json() == {"detail": "The exam date can't be in the past."}


def test_a_user_id_in_the_body_is_ignored(api, db_session):
    add(api, name="Java", headers=ARJUN)
    arjun_id = db_session.scalar(select(User.id).where(User.email == "arjun@example.com"))

    add(api, name="Hacked", user_id=arjun_id)

    assert [s["name"] for s in api.get(SUBJECTS, headers=ARJUN).json()] == ["Java"]
    assert [s["name"] for s in api.get(SUBJECTS, headers=PRIYA).json()] == ["Hacked"]


def test_the_list_is_sorted_a_to_z_ignoring_case(api):
    for name in ["java", "DBMS", "Algorithms"]:
        add(api, name=name)
    assert [s["name"] for s in api.get(SUBJECTS, headers=PRIYA).json()] == ["Algorithms", "DBMS", "java"]


def test_a_new_student_has_an_empty_list(api):
    assert api.get(SUBJECTS, headers=PRIYA).json() == []


# --- Pure rules -----------------------------------------------------------------------------


def test_today_uses_the_students_time_zone():
    # 20:00 UTC on 1 March is already 2 March in India.
    now = datetime(2027, 3, 1, 20, 0, tzinfo=UTC)
    assert today_in("Asia/Kolkata", now) == date(2027, 3, 2)
    assert today_in("UTC", now) == date(2027, 3, 1)
    assert today_in("Not/AZone", now) == date(2027, 3, 1)


def test_exam_date_rule():
    today = date(2027, 3, 2)
    assert exam_date_error(None, today) is None
    assert exam_date_error(today, today) is None
    assert exam_date_error(date(2027, 3, 3), today) is None
    assert exam_date_error(date(2027, 3, 1), today) == "The exam date can't be in the past."
