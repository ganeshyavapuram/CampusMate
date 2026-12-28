"""AI-02: timeouts, retries and fallback models, with a fake network (US-016, ADR-018)."""
import json

import httpx
import pytest

from core.config import Settings
from core.exceptions import AIUnavailableError
from utils import ai_client

OK = {"choices": [{"message": {"content": " Revise joins today. "}}]}


@pytest.fixture()
def provider(monkeypatch):
    """provider(answers) answers request 1 with answers[0], and so on; returns the requests seen."""
    settings = Settings(
        _env_file=None, openrouter_api_key="test-key", ai_model="main:free", ai_fallback_models="second:free"
    )
    monkeypatch.setattr(ai_client, "get_settings", lambda: settings)

    def setup(*answers):
        seen, left = [], list(answers)

        def handle(request):
            seen.append({**json.loads(request.content), "auth": request.headers["authorization"]})
            answer = left.pop(0)
            if isinstance(answer, Exception):
                raise answer
            return httpx.Response(answer, json=OK if answer == 200 else {"error": {"message": "no"}})

        monkeypatch.setattr(ai_client, "_new_client", lambda: httpx.Client(transport=httpx.MockTransport(handle)))
        return seen

    return setup


def test_the_reply_text_is_returned(provider):
    seen = provider(200)
    assert ai_client.ask_ai("One study tip") == "Revise joins today."
    assert seen[0]["auth"] == "Bearer test-key"
    assert seen[0]["messages"] == [{"role": "user", "content": "One study tip"}]
    assert seen[0]["provider"] == {"data_collection": "deny"}


@pytest.mark.parametrize("failure", [500, 503, httpx.ReadTimeout("slow"), httpx.ConnectError("down")])
def test_a_temporary_failure_is_retried_once_then_the_next_model_is_used(provider, failure):
    seen = provider(failure, failure, 200)
    assert ai_client.ask_ai("tip") == "Revise joins today."
    assert [r["model"] for r in seen] == ["main:free", "main:free", "second:free"]


@pytest.mark.parametrize("status", [400, 404])
def test_a_model_that_does_not_exist_goes_straight_to_the_fallback(provider, status):
    seen = provider(status, 200)
    ai_client.ask_ai("tip")
    assert [r["model"] for r in seen] == ["main:free", "second:free"]


@pytest.mark.parametrize("status", [401, 402, 403, 429])
def test_key_payment_and_rate_limit_errors_are_never_retried(provider, status):
    seen = provider(status)
    with pytest.raises(AIUnavailableError, match="unavailable"):
        ai_client.ask_ai("tip")
    assert len(seen) == 1


def test_when_every_model_fails_the_error_is_friendly(provider):
    seen = provider(500, 500, 500, 500)
    with pytest.raises(AIUnavailableError, match="try again later"):
        ai_client.ask_ai("tip")
    assert len(seen) == 4


def test_no_new_attempt_starts_after_the_total_time(provider, monkeypatch):
    seen = provider(httpx.ReadTimeout("slow"), 200)
    clock = iter([0, 0, 66])
    monkeypatch.setattr(ai_client.time, "monotonic", lambda: next(clock))
    with pytest.raises(AIUnavailableError):
        ai_client.ask_ai("tip")
    assert len(seen) == 1


def test_a_reply_that_trickles_in_is_cut_off(provider, monkeypatch):
    provider(200)
    clock = iter([0, 0, 61, 66])
    monkeypatch.setattr(ai_client.time, "monotonic", lambda: next(clock))
    with pytest.raises(AIUnavailableError):
        ai_client.ask_ai("tip")


def test_without_a_key_nothing_is_sent():
    with pytest.raises(AIUnavailableError):
        ai_client.ask_ai("tip")
