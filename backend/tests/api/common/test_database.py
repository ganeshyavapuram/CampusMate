from datetime import date, time

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from db.database import Base
from db.models import (
    AiUsage,
    Assignment,
    Attendance,
    ClassSchedule,
    DailySuggestion,
    GamificationRecord,
    Note,
    QuizAttempt,
    StudySession,
    Subject,
    User,
    UserBadge,
    XpEvent,
)


def make_user(db, uid="firebase-1", email="priya@example.com"):
    user = User(firebase_uid=uid, name="Priya", email=email)
    db.add(user)
    db.flush()
    return user


def test_ids_are_uuids(db_session):
    user = make_user(db_session)
    assert len(user.id) == 36 and user.id.count("-") == 4


def test_attendance_is_unique_per_subject_and_date(db_session):
    user = make_user(db_session)
    subject = Subject(user_id=user.id, name="DBMS")
    db_session.add(subject)
    db_session.flush()
    db_session.add(Attendance(subject_id=subject.id, date=date(2026, 10, 19), present=True))
    db_session.flush()
    db_session.add(Attendance(subject_id=subject.id, date=date(2026, 10, 19), present=False))
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_deleting_a_subject_deletes_its_records(db_session):
    user = make_user(db_session)
    subject = Subject(user_id=user.id, name="DBMS")
    db_session.add(subject)
    db_session.flush()
    db_session.add_all([
        Assignment(subject_id=subject.id, title="ER diagram", due_date=date(2026, 11, 30)),
        StudySession(subject_id=subject.id, scheduled_date=date(2026, 10, 20), duration_minutes=45),
        Note(subject_id=subject.id, title="Normalisation notes"),
        Attendance(subject_id=subject.id, date=date(2026, 10, 19), present=True),
    ])
    db_session.commit()

    db_session.delete(subject)
    db_session.commit()

    for model in (Assignment, StudySession, Note, Attendance):
        assert db_session.scalars(select(model)).all() == []


def test_deleting_a_user_deletes_everything(db_session):
    user = make_user(db_session)
    db_session.add(GamificationRecord(user_id=user.id))
    db_session.add(Subject(user_id=user.id, name="Maths"))
    db_session.commit()

    db_session.delete(user)
    db_session.commit()

    assert db_session.scalars(select(Subject)).all() == []
    assert db_session.scalars(select(GamificationRecord)).all() == []


def test_session_duration_must_be_positive(db_session):
    user = make_user(db_session)
    subject = Subject(user_id=user.id, name="DBMS")
    db_session.add(subject)
    db_session.flush()
    db_session.add(StudySession(subject_id=subject.id, scheduled_date=date(2026, 10, 20), duration_minutes=0))
    with pytest.raises(IntegrityError):
        db_session.flush()


# --- DB-04 ----------------------------------------------------------------------------------

DAY = date(2026, 10, 19)


@pytest.mark.parametrize(
    "make_row",
    [
        lambda user_id: UserBadge(user_id=user_id, badge_code="first_step"),
        lambda user_id: XpEvent(user_id=user_id, source_type="assignment", source_id="a-1", points=10),
        lambda user_id: DailySuggestion(user_id=user_id, date=DAY, text="Revise joins."),
        lambda user_id: AiUsage(user_id=user_id, date=DAY),
    ],
    ids=["badge", "xp_event", "daily_suggestion", "ai_usage"],
)
def test_once_per_student_rows_cannot_repeat(db_session, make_row):
    priya = make_user(db_session)
    arjun = make_user(db_session, uid="firebase-2", email="arjun@example.com")
    db_session.add_all([make_row(priya.id), make_row(arjun.id)])  # two students may each have one
    db_session.flush()

    db_session.add(make_row(priya.id))
    with pytest.raises(IntegrityError, match="(?i)unique"):
        db_session.flush()


@pytest.mark.parametrize(
    ("weekday", "start", "end"),
    [(7, time(9), time(10)), (-1, time(9), time(10)), (0, time(10), time(10)), (0, time(11), time(10))],
)
def test_impossible_class_slots_are_refused(db_session, weekday, start, end):
    user = make_user(db_session)
    subject = Subject(user_id=user.id, name="DBMS")
    db_session.add(subject)
    db_session.flush()
    db_session.add(ClassSchedule(subject_id=subject.id, weekday=weekday, start_time=start, end_time=end))
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_every_foreign_key_cascades():
    keys = [key for table in Base.metadata.tables.values() for key in table.foreign_keys]
    assert keys and all(key.ondelete == "CASCADE" for key in keys)


def test_deleting_a_user_empties_every_table(db_session):
    user = make_user(db_session)
    subject = Subject(user_id=user.id, name="DBMS")
    db_session.add(subject)
    db_session.flush()
    note = Note(subject_id=subject.id, title="Normalisation")
    db_session.add(note)
    db_session.flush()
    db_session.add_all([
        GamificationRecord(user_id=user.id),
        Assignment(subject_id=subject.id, title="ER diagram", due_date=DAY),
        StudySession(subject_id=subject.id, scheduled_date=DAY, duration_minutes=45),
        Attendance(subject_id=subject.id, date=DAY, present=True),
        ClassSchedule(subject_id=subject.id, weekday=0, start_time=time(9), end_time=time(10)),
        QuizAttempt(note_id=note.id, score=6, total=8),
        DailySuggestion(user_id=user.id, date=DAY, text="Revise joins."),
        UserBadge(user_id=user.id, badge_code="first_step"),
        XpEvent(user_id=user.id, source_type="assignment", source_id="a-1", points=10),
        AiUsage(user_id=user.id, date=DAY, count=1),
    ])
    db_session.commit()

    def rows():
        return {t.name: db_session.scalar(select(func.count()).select_from(t)) for t in Base.metadata.sorted_tables}

    assert all(count == 1 for count in rows().values()), "every table needs a row for this test to prove anything"
    db_session.delete(user)
    db_session.commit()
    assert not any(rows().values())
