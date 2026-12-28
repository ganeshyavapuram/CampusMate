"""Reads JSON out of an AI reply and checks its shape."""
import logging
import re
from typing import TypeVar

from pydantic import TypeAdapter, ValidationError

from core.exceptions import AIUnavailableError

logger = logging.getLogger(__name__)
T = TypeVar("T")

_FENCED = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def parse_reply(reply: str, shape: type[T], message: str) -> T:
    """The reply as `shape`. Anything else raises AIUnavailableError with `message` (US-016)."""
    fenced = _FENCED.search(reply)
    try:
        return TypeAdapter(shape).validate_json(fenced.group(1) if fenced else reply)
    except ValidationError as error:
        logger.warning("Unusable AI reply: %d problem(s), first: %s", error.error_count(), error.errors()[0]["msg"])
        raise AIUnavailableError(message) from None
