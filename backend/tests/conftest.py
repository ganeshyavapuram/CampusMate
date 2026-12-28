"""Test setup: every test run uses a fresh temporary SQLite database, never campusmate.db.

Set TEST_DATABASE_URL to run the same tests against another database instead; CI uses it to run
them a second time on PostgreSQL (ADR-006). Tables are created and dropped by the tests themselves,
so point it only at an empty database made for testing.
"""
import os
import tempfile

_tmp_dir = tempfile.mkdtemp(prefix="campusmate-tests-")
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{_tmp_dir}/test.db"

# Tests never call the real AI, even when backend/.env holds a key (ADR-028).
os.environ["OPENROUTER_API_KEY"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import db.models  # noqa: E402,F401
from app.main import app  # noqa: E402
from db.database import Base, SessionLocal, engine  # noqa: E402


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture()
def db_session():
    Base.metadata.create_all(engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)


@pytest.fixture()
def fake_verify(monkeypatch):
    """Replaces the Firebase check: tokens in tests/fakes.py TOKENS are valid, anything else is not."""
    import api.auth.auth_dependency as auth_dependency
    from core.security import InvalidTokenError
    from tests.fakes import TOKENS

    def verify(token: str) -> dict:
        if token in TOKENS:
            return TOKENS[token]
        raise InvalidTokenError("bad token")

    monkeypatch.setattr(auth_dependency, "verify_firebase_token", verify)
