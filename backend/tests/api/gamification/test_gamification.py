"""GAME-01, GAME-02 and GAME-05: XP, streaks and badges against the database (US-034 to US-036, ADR-021)."""
from datetime import date, timedelta
import pytest
from sqlalchemy import select

from api.gamification.gamification_rules import XP_ASSIGNMENT, XP_SESSION
from api.gamification.gamification_service import award_xp, check_badges, record_activity
from db.models import GamificationRecord, Note, QuizAttempt, Subject, User, UserBadge, XpEvent
from tests.fakes import bearer


@pytest.fixture()
def student(db_session):
    return make_student(db_session)


def make_student(db, uid="u1"):
    user = User(firebase_uid=uid, name="Priya", email=f"{uid}@example.com")
    db.add(user)
    db.flush()
    db.add(GamificationRecord(user_id=user.id))
    db.commit()
    return user


def record(db, user) -> GamificationRecord:
    db.expire_all()
    return db.scalar(select(GamificationRecord).where(GamificationRecord.user_id == user.id))


def test_the_agreed_points():
    assert (XP_ASSIGNMENT, XP_SESSION) == (20, 10)


def test_an_award_adds_exactly_its_points(db_session, student):
    assert award_xp(db_session, student.id, "assignment", "a-1", XP_ASSIGNMENT) == 20
    db_session.commit()
    assert record(db_session, student).xp_total == 20


def test_the_same_item_earns_xp_only_once(db_session, student):
    award_xp(db_session, student.id, "assignment", "a-1", XP_ASSIGNMENT)
    assert award_xp(db_session, student.id, "assignment", "a-1", XP_ASSIGNMENT) == 0
    db_session.commit()
    assert record(db_session, student).xp_total == 20
    assert len(db_session.scalars(select(XpEvent)).all()) == 1


def test_different_items_add_up_and_students_are_separate(db_session, student):
    other = make_student(db_session, "u2")
    award_xp(db_session, student.id, "assignment", "a-1", XP_ASSIGNMENT)
    award_xp(db_session, student.id, "study_session", "a-1", XP_SESSION)
    db_session.commit()
    assert record(db_session, student).xp_total == 30
    assert record(db_session, other).xp_total == 0


def test_undoing_the_action_undoes_the_award(db_session, student):
    award_xp(db_session, student.id, "assignment", "a-1", XP_ASSIGNMENT)
    db_session.rollback()
    assert record(db_session, student).xp_total == 0
    assert db_session.scalars(select(XpEvent)).all() == []


# --- GAME-02 --------------------------------------------------------------------------------

DAY_1 = date(2026, 10, 19)


def test_the_streak_counts_days_not_activities(db_session, student):
    assert record_activity(db_session, student.id, DAY_1) == 1
    assert record_activity(db_session, student.id, DAY_1 + timedelta(days=1)) == 2
    assert record_activity(db_session, student.id, DAY_1 + timedelta(days=1)) == 2


def test_skipping_a_day_starts_again_at_1(db_session, student):
    record_activity(db_session, student.id, DAY_1)
    record_activity(db_session, student.id, DAY_1 + timedelta(days=1))
    assert record_activity(db_session, student.id, DAY_1 + timedelta(days=3)) == 1


def test_seven_days_in_a_row_earn_the_badge_exactly_once(db_session, student):
    def badges():
        return [b.badge_code for b in db_session.scalars(select(UserBadge))]

    for day in range(6):
        record_activity(db_session, student.id, DAY_1 + timedelta(days=day))
    assert badges() == []
    for day in (6, 7):
        record_activity(db_session, student.id, DAY_1 + timedelta(days=day))
    for day in range(20, 28):  # a second seven-day streak later
        record_activity(db_session, student.id, DAY_1 + timedelta(days=day))
    db_session.commit()
    assert badges() == ["7_DAY_STREAK"]


# --- GAME-05 --------------------------------------------------------------------------------


def test_the_first_completion_unlocks_first_step(db_session, student):
    assert check_badges(db_session, student.id) == []
    award_xp(db_session, student.id, "study_session", "s-1", XP_SESSION)
    assert check_badges(db_session, student.id) == ["First Step"]


def test_the_tenth_assignment_unlocks_assignment_ace_once(db_session, student):
    unlocked = []
    for n in range(12):
        award_xp(db_session, student.id, "assignment", f"a-{n}", XP_ASSIGNMENT)
        unlocked.append(check_badges(db_session, student.id))
    assert unlocked[9] == ["Assignment Ace"]
    assert sum("Assignment Ace" in names for names in unlocked) == 1


def test_only_a_perfect_quiz_unlocks_perfect_score(db_session, student):
    subject = Subject(user_id=student.id, name="DBMS")
    db_session.add(subject)
    db_session.flush()
    note = Note(subject_id=subject.id, title="Joins")
    db_session.add(note)
    db_session.flush()
    db_session.add(QuizAttempt(note_id=note.id, score=7, total=8))
    assert check_badges(db_session, student.id) == []
    db_session.add(QuizAttempt(note_id=note.id, score=8, total=8))
    assert check_badges(db_session, student.id) == ["Perfect Score"]


def test_the_rewards_endpoint(client, db_session, fake_verify):
    headers = bearer("priya-token")
    new = client.get("/api/v1/rewards", headers=headers).json()
    assert (new["xp_total"], new["level"], new["current_streak"]) == (0, 1, 0)
    assert len(new["badges"]) == 4 and all(b["earned_at"] is None for b in new["badges"])

    priya = db_session.scalar(select(User))
    award_xp(db_session, priya.id, "assignment", "a-1", 140)
    check_badges(db_session, priya.id)
    db_session.commit()
    rewards = client.get("/api/v1/rewards", headers=headers).json()
    assert (rewards["level"], rewards["xp_in_level"], rewards["xp_to_next_level"]) == (2, 40, 60)
    assert [b["code"] for b in rewards["badges"] if b["earned_at"]] == ["FIRST_STEP"]
