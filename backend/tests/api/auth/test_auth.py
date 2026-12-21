import pytest
from firebase_admin import auth

import api.auth.auth_dependency as auth_dependency
from core.security import InvalidTokenError, verify_firebase_token

ME = "/api/v1/me"


@pytest.fixture()
def fake_verify(monkeypatch):
    """Replaces the Firebase check so tests run offline: 'good-token' is valid, anything else is not."""

    def verify(token: str) -> dict:
        if token == "good-token":
            return {"uid": "student-123", "email": "priya@example.com", "name": "Priya"}
        raise InvalidTokenError("bad token")

    monkeypatch.setattr(auth_dependency, "verify_firebase_token", verify)


def test_me_without_a_token_returns_401(client):
    response = client.get(ME)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert "uid" not in response.text


def test_me_with_an_invalid_token_returns_401(client, fake_verify):
    response = client.get(ME, headers={"Authorization": "Bearer forged-token"})
    assert response.status_code == 401


def test_me_with_a_non_bearer_header_returns_401(client, fake_verify):
    response = client.get(ME, headers={"Authorization": "Basic good-token"})
    assert response.status_code == 401


def test_me_with_a_valid_token_returns_the_uid(client, fake_verify):
    response = client.get(ME, headers={"Authorization": "Bearer good-token"})
    assert response.status_code == 200
    assert response.json() == {"uid": "student-123"}


def test_me_returns_503_when_firebase_keys_are_unreachable(client, monkeypatch):
    def verify(token: str) -> dict:
        raise auth.CertificateFetchError("keys unreachable", cause=None)

    monkeypatch.setattr(auth_dependency, "verify_firebase_token", verify)
    response = client.get(ME, headers={"Authorization": "Bearer good-token"})
    assert response.status_code == 503


# The real Firebase check, without network: malformed tokens fail before any key is fetched,
# and no service-account key is needed.
@pytest.mark.parametrize("token", ["", "not-a-token", "eyJhbGciOiJSUzI1NiJ9.eyJzdWIiOiJ4In0.c2ln"])
def test_real_verification_rejects_malformed_tokens(token):
    with pytest.raises(InvalidTokenError):
        verify_firebase_token(token)
