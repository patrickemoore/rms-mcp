"""One shared RMS auth token, fetched on demand and refreshed before it expires."""

import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

import anyio

REFRESH_MARGIN = 5 * 60
FALLBACK_LIFETIME = 50 * 60
Fetch = Callable[[], Awaitable[dict[str, Any]]]


class TokenCache:
    """Caches the token from ``POST /authToken``; nothing else is stored."""

    def __init__(self, fetch: Fetch, clock: Callable[[], float] = time.time) -> None:
        """``fetch`` calls RMS and returns the decoded authToken response."""
        self._fetch, self._clock = fetch, clock
        self._token: str | None = None
        self._refresh_at = 0.0
        self._lock = anyio.Lock()

    async def get(self) -> str:
        """Return a token valid for at least five more minutes."""
        async with self._lock:
            if self._token is None or self._clock() >= self._refresh_at:
                body = await self._fetch()
                self._token = str(body["token"])
                self._refresh_at = self._expiry(body.get("expiryDate")) - REFRESH_MARGIN
            return self._token

    def clear(self) -> None:
        """Forget the token, e.g. after RMS rejected it."""
        self._token = None

    def _expiry(self, raw: object) -> float:
        parsed = parse_expiry(raw)
        return parsed if parsed is not None else self._clock() + FALLBACK_LIFETIME


def parse_expiry(raw: object) -> float | None:
    """Read RMS's UTC ``expiryDate`` (``YYYY-MM-DD HH:MM:SS`` or ISO 8601) as a timestamp."""
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip().replace(" ", "T", 1).removesuffix("Z")
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return None
    return (moment if moment.tzinfo else moment.replace(tzinfo=UTC)).timestamp()
