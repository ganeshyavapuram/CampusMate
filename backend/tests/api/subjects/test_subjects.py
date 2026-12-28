"""SUBJ-01: add and list subjects (US-005, US-006, ADR-011)."""
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import func, select

from api.subjects.subjects_validation import exam_date_error
from db.models import Assignment, Attendance, Note, StudySession, Subject, User
from tests.fakes import bearer
from utils.dates import today_in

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


# --- SUBJ-03: edit and delete -----------------------------------------------------------------


def subject_id(api, name, headers=PRIYA, **fields) -> str:
    return add(api, headers=headers, name=name, **fields).json()["id"]


def patch(api, sid, headers=PRIYA, **body):
    return api.patch(f"{SUBJECTS}/{sid}", json=body, headers=headers)


def add_records(db, sid: str) -> None:
    """One or more records of every kind that belongs to a subject."""
    today = date.today()
    db.add_all(
        [
            Assignment(subject_id=sid, title="ER diagram", due_date=today),
            Assignment(subject_id=sid, title="Normalisation", due_date=today),
            Note(subject_id=sid, title="Unit 1"),
            StudySession(subject_id=sid, scheduled_date=today, duration_minutes=60),
            Attendance(subject_id=sid, date=today, present=True),
            Attendance(subject_id=sid, date=today - timedelta(days=1), present=False),
        ]
    )
    db.commit()


def record_counts(db, sid: str) -> dict[str, int]:
    def count(model) -> int:
        return db.scalar(select(func.count()).select_from(model).where(model.subject_id == sid))

    return {
        "assignments": count(Assignment),
        "notes": count(Note),
        "study_sessions": count(StudySession),
        "attendance_records": count(Attendance),
    }


def test_fixing_a_typo_in_the_name_works(api):
    sid = subject_id(api, "Cumputer Networks")
    response = patch(api, sid, name="Computer Networks")
    assert response.status_code == 200
    assert response.json()["name"] == "Computer Networks"
    assert [s["name"] for s in api.get(SUBJECTS, headers=PRIYA).json()] == ["Computer Networks"]


def test_renaming_to_an_existing_name_returns_409(api):
    add(api, name="Computer Networks")
    sid = subject_id(api, "Cumputer Networks")
    response = patch(api, sid, name="computer networks")
    assert response.status_code == 409
    assert response.json() == {"detail": 'You already have a subject called "computer networks".'}


def test_a_subject_may_change_the_case_of_its_own_name(api):
    sid = subject_id(api, "dbms")
    assert patch(api, sid, name="DBMS").json()["name"] == "DBMS"


def test_renaming_to_another_students_subject_name_is_fine(api):
    add(api, headers=ARJUN, name="Java")
    sid = subject_id(api, "Jvaa")
    assert patch(api, sid, name="Java").status_code == 200


def test_a_past_exam_date_in_an_edit_returns_422(api):
    sid = subject_id(api, "DBMS")
    past = (date.today() - timedelta(days=2)).isoformat()
    response = patch(api, sid, exam_date=past)
    assert response.status_code == 422
    assert response.json() == {"detail": "The exam date can't be in the past."}


def test_weak_flag_and_exam_date_can_be_set_changed_and_cleared(api):
    sid = subject_id(api, "DBMS")
    exam = (date.today() + timedelta(days=10)).isoformat()

    body = patch(api, sid, is_weak_subject=True, exam_date=exam).json()
    assert (body["is_weak_subject"], body["exam_date"]) == (True, exam)

    body = patch(api, sid, exam_date=None).json()
    assert (body["name"], body["is_weak_subject"], body["exam_date"]) == ("DBMS", True, None)


def test_only_the_fields_sent_change(api):
    exam = (date.today() + timedelta(days=5)).isoformat()
    sid = subject_id(api, "DBMS", is_weak_subject=True, exam_date=exam)
    body = patch(api, sid, name="Databases").json()
    assert (body["name"], body["is_weak_subject"], body["exam_date"]) == ("Databases", True, exam)


def test_a_subject_whose_exam_has_passed_can_still_be_renamed(api, db_session):
    sid = subject_id(api, "DBMS")
    db_session.get(Subject, sid).exam_date = date.today() - timedelta(days=30)
    db_session.commit()
    assert patch(api, sid, name="Databases").status_code == 200


@pytest.mark.parametrize("body", [{"name": None}, {"is_weak_subject": None}, {"name": "  "}, {"name": "x" * 101}])
def test_invalid_edits_return_422(api, body):
    sid = subject_id(api, "DBMS")
    assert api.patch(f"{SUBJECTS}/{sid}", json=body, headers=PRIYA).status_code == 422


def test_delete_preview_counts_what_will_be_removed(api, db_session):
    sid = subject_id(api, "DBMS")
    add_records(db_session, sid)
    response = api.get(f"{SUBJECTS}/{sid}/delete-preview", headers=PRIYA)
    assert response.status_code == 200
    assert response.json() == {"assignments": 2, "notes": 1, "study_sessions": 1, "attendance_records": 2}


def test_after_delete_none_of_the_subjects_records_remain(api, db_session):
    sid = subject_id(api, "DBMS")
    keep = subject_id(api, "Java")
    add_records(db_session, sid)
    add_records(db_session, keep)

    response = api.delete(f"{SUBJECTS}/{sid}", headers=PRIYA)

    assert response.status_code == 204
    db_session.expire_all()
    assert db_session.get(Subject, sid) is None
    assert record_counts(db_session, sid) == {
        "assignments": 0, "notes": 0, "study_sessions": 0, "attendance_records": 0
    }
    assert record_counts(db_session, keep) == {
        "assignments": 2, "notes": 1, "study_sessions": 1, "attendance_records": 2
    }
    assert [s["name"] for s in api.get(SUBJECTS, headers=PRIYA).json()] == ["Java"]


def test_another_students_subject_returns_404_and_is_left_alone(api, db_session):
    theirs = subject_id(api, "Java", headers=ARJUN)
    add_records(db_session, theirs)

    assert patch(api, theirs, name="Mine now").status_code == 404
    assert api.get(f"{SUBJECTS}/{theirs}/delete-preview", headers=PRIYA).status_code == 404
    assert api.delete(f"{SUBJECTS}/{theirs}", headers=PRIYA).status_code == 404
    assert patch(api, theirs, name="Mine now").json() == {"detail": "Subject not found."}

    assert [s["name"] for s in api.get(SUBJECTS, headers=ARJUN).json()] == ["Java"]
    assert record_counts(db_session, theirs)["assignments"] == 2


@pytest.mark.parametrize("sid", ["00000000-0000-0000-0000-000000000000", "not-an-id"])
def test_an_unknown_subject_id_returns_404(api, sid):
    assert patch(api, sid, name="X").status_code == 404
    assert api.get(f"{SUBJECTS}/{sid}/delete-preview", headers=PRIYA).status_code == 404
    assert api.delete(f"{SUBJECTS}/{sid}", headers=PRIYA).status_code == 404


def test_deleting_twice_returns_404_the_second_time(api):
    sid = subject_id(api, "DBMS")
    assert api.delete(f"{SUBJECTS}/{sid}", headers=PRIYA).status_code == 204
    assert api.delete(f"{SUBJECTS}/{sid}", headers=PRIYA).status_code == 404
