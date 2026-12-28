"""The only file that talks to the AI provider (ADR-005). Services call it through utils/ai_quota.py."""
import json
import logging
import time

import httpx

from core.config import get_settings
from core.exceptions import AIUnavailableError

logger = logging.getLogger(__name__)

URL = "https://openrouter.ai/api/v1/chat/completions"
ATTEMPT_SECONDS = 60
# All attempts together stop here, so the student has an answer within 70 seconds (US-016).
TOTAL_SECONDS = 65


class _TryAgain(Exception):
    """A timeout, a lost connection or a 5xx: the same model may work on a second try."""


class _TryNextModel(Exception):
    """This model can't answer, for example because its ID no longer exists."""


def is_configured() -> bool:
    settings = get_settings()
    return bool(settings.openrouter_api_key and settings.ai_models)


def ask_ai(prompt: str) -> str:
    """Sends one prompt and returns the reply text, or raises AIUnavailableError.

    Each model gets one retry after a timeout or server error, then the next model is tried
    (ADR-018). Rate-limit, payment and key errors stop at once: more requests would only use up
    the shared daily quota.
    """
    if not is_configured():
        logger.warning("AI request skipped: OPENROUTER_API_KEY or AI_MODEL is not set.")
        raise AIUnavailableError()
    deadline = time.monotonic() + TOTAL_SECONDS
    with _new_client() as client:
        for model in get_settings().ai_models:
            for _attempt in range(2):
                try:
                    return _send(client, model, prompt, deadline)
                except _TryAgain as error:
                    logger.warning("AI model %s: %s", model, error)
                except _TryNextModel as error:
                    logger.warning("AI model %s: %s", model, error)
                    break
    raise AIUnavailableError()


def _new_client() -> httpx.Client:
    return httpx.Client()


def _send(client: httpx.Client, model: str, prompt: str, deadline: float) -> str:
    now = time.monotonic()
    if now >= deadline:
        raise AIUnavailableError()
    stop_at = min(deadline, now + ATTEMPT_SECONDS)
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        # Skip providers that keep or train on prompts (ADR-022).
        "provider": {"data_collection": "deny"},
    }
    headers = {"Authorization": f"Bearer {get_settings().openrouter_api_key}"}
    try:
        with client.stream("POST", URL, json=body, headers=headers, timeout=stop_at - now) as response:
            # httpx only limits the wait for each piece, so the whole reply is timed here.
            content = b""
            for piece in response.iter_bytes():
                content += piece
                if time.monotonic() > stop_at:
                    raise _TryAgain("timed out")
    except httpx.TransportError as error:
        raise _TryAgain(type(error).__name__) from None
    return _read_reply(response.status_code, content)


def _read_reply(status: int, content: bytes) -> str:
    if status in (401, 402, 403, 429):
        logger.warning("AI request refused with HTTP %s", status)
        raise AIUnavailableError()
    if status >= 500:
        raise _TryAgain(f"HTTP {status}")
    if status != 200:
        raise _TryNextModel(f"HTTP {status}")
    try:
        text = json.loads(content)["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError):
        raise _TryNextModel("unexpected reply format") from None
    if not isinstance(text, str) or not text.strip():
        raise _TryNextModel("empty reply")
    return text.strip()
