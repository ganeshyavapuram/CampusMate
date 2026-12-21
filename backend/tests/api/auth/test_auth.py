import pytest
from firebase_admin import auth
from sqlalchemy import func, select

import api.auth.auth_dependency as auth_dependency
from api.auth.auth_schemas import FirebaseUser
from api.auth.auth_service import MissingEmailError, get_or_create_user
from core.security import InvalidTokenError, verify_firebase_token
from db.models import GamificationRecord, User

ME = "/api/v1/me"

TOKENS = {
    "priya-token": {"uid": "student-123", "email": "priya@example.com", "name": "Priya Sharma"},
    "arjun-token": {"uid": "student-456", "email": "arjun@example.com", "name": "Arjun"},
}


@pytest.fixture()
def fake_verify(monkeypatch):
    """Replaces the Firebase check so tests run offline: tokens in TOKENS are valid, anything else is not."""

    def verify(token: str) -> dict:
        if token in TOKENS:
            return TOKENS[token]
        raise InvalidTokenError("bad token")

    monkeypatch.setattr(auth_dependency, "verify_firebase_token", verify)


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def counts(db) -> tuple[int, int]:
    return (
        db.scalar(select(func.count()).select_from(User)),
        db.scalar(select(func.count()).select_from(GamificationRecord)),
    )


# --- AUTH-06: the token check -------------------------------------------------------------


def test_me_without_a_token_returns_401(client, db_session):
    response = client.get(ME)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert "uid" not in response.text


def test_me_with_an_invalid_token_returns_401(client, db_session, fake_verify):
    response = client.get(ME, headers=bearer("forged-token"))
    assert response.status_code == 401
    assert counts(db_session) == (0, 0)


def test_me_with_a_non_bearer_header_returns_401(client, db_session, fake_verify):
    response = client.get(ME, headers={"Authorization": "Basic priya-token"})
    assert response.status_code == 401


def test_me_with_a_valid_token_returns_the_student(client, db_session, fake_verify):
    response = client.get(ME, headers=bearer("priya-token"))
    assert response.status_code == 200
    assert response.json() == {"uid": "student-123", "name": "Priya Sharma", "email": "priya@example.com"}


def test_me_returns_503_when_firebase_keys_are_unreachable(client, db_session, monkeypatch):
    def verify(token: str) -> dict:
        raise auth.CertificateFetchError("keys unreachable", cause=None)

    monkeypatch.setattr(auth_dependency, "verify_firebase_token", verify)
    response = client.get(ME, headers=bearer("priya-token"))
    assert response.status_code == 503


# The real Firebase check, without network: malformed tokens fail before any key is fetched,
# and no service-account key is needed.
@pytest.mark.parametrize("token", ["", "not-a-token", "eyJhbGciOiJSUzI1NiJ9.eyJzdWIiOiJ4In0.c2ln"])  # gitleaks:allow (fake unsigned test token)
def test_real_verification_rejects_malformed_tokens(token):
    with pytest.raises(InvalidTokenError):
        verify_firebase_token(token)


# --- AUTH-07: user records on first sign-in (US-001, TC-AUTH-03) ----------------------------


def test_first_sign_in_creates_one_user_and_one_gamification_record(client, db_session, fake_verify):
    assert counts(db_session) == (0, 0)

    client.get(ME, headers=bearer("priya-token"))

    assert counts(db_session) == (1, 1)
    user = db_session.scalar(select(User))
    assert (user.firebase_uid, user.name, user.email) == ("student-123", "Priya Sharma", "priya@example.com")
    record = db_session.scalar(select(GamificationRecord))
    assert (record.user_id, record.xp_total, record.current_streak) == (user.id, 0, 0)


def test_signing_in_again_creates_no_new_records(client, db_session, fake_verify):
    client.get(ME, headers=bearer("priya-token"))
    client.get(ME, headers=bearer("priya-token"))

    assert counts(db_session) == (1, 1)


def test_each_student_gets_their_own_records(client, db_session, fake_verify):
    client.get(ME, headers=bearer("priya-token"))
    client.get(ME, headers=bearer("arjun-token"))

    assert counts(db_session) == (2, 2)


def test_a_rejected_token_creates_no_records(client, db_session, fake_verify):
    client.get(ME, headers=bearer("forged-token"))

    assert counts(db_session) == (0, 0)


def test_name_falls_back_to_the_email_when_the_token_has_none(db_session):
    user = get_or_create_user(db_session, FirebaseUser(uid="u1", email="meera.k@example.com", name=None))
    assert user.name == "meera.k"


def test_long_names_are_cut_to_the_column_length(db_session):
    user = get_or_create_user(db_session, FirebaseUser(uid="u1", email="a@example.com", name="x" * 150))
    assert len(user.name) == 100


def test_an_account_without_an_email_is_refused(client, db_session, monkeypatch):
    monkeypatch.setattr(auth_dependency, "verify_firebase_token", lambda token: {"uid": "no-email"})
    response = client.get(ME, headers=bearer("any-token"))

    assert response.status_code == 401
    assert counts(db_session) == (0, 0)
    with pytest.raises(MissingEmailError):
        get_or_create_user(db_session, FirebaseUser(uid="no-email"))


def test_a_simultaneous_first_sign_in_reuses_the_row_the_other_request_made(db_session):
    # Simulate the race: another request commits the student between our lookup and our insert.
    from db.database import SessionLocal

    other = SessionLocal()
    get_or_create_user(other, FirebaseUser(uid="student-123", email="priya@example.com", name="Priya"))
    other.close()

    original_scalar = db_session.scalar
    calls = {"n": 0}

    def scalar_missing_first_time(stmt):
        calls["n"] += 1
        return None if calls["n"] == 1 else original_scalar(stmt)

    db_session.scalar = scalar_missing_first_time
    user = get_or_create_user(db_session, FirebaseUser(uid="student-123", email="priya@example.com", name="Priya"))
    db_session.scalar = original_scalar

    assert user.firebase_uid == "student-123"
    assert counts(db_session) == (1, 1)
