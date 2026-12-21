"""Fake sign-ins shared by the API tests, so they run offline (ADR-028).

Use the fake_verify fixture from conftest.py, then send bearer("priya-token") as the headers.
"""

TOKENS = {
    "priya-token": {"uid": "student-123", "email": "priya@example.com", "name": "Priya Sharma"},
    "arjun-token": {"uid": "student-456", "email": "arjun@example.com", "name": "Arjun"},
}


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
