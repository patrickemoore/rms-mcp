"""Token caching and expiry parsing."""

from typing import Any

import pytest

from rms_mcp.rms.token import FALLBACK_LIFETIME, REFRESH_MARGIN, TokenCache, parse_expiry

pytestmark = pytest.mark.anyio


def test_parse_expiry_formats() -> None:
    assert parse_expiry("1970-01-01 00:01:00") == 60
    assert parse_expiry("1970-01-01T00:01:00Z") == 60
    assert parse_expiry("1970-01-01T01:01:00+01:00") == 60
    assert parse_expiry("soon") is None
    assert parse_expiry(None) is None


async def test_reuses_until_margin_then_refreshes() -> None:
    now = [0.0]
    calls: list[int] = []

    async def fetch() -> dict[str, Any]:
        calls.append(1)
        return {"token": f"t{len(calls)}", "expiryDate": "1970-01-01 01:00:00"}

    cache = TokenCache(fetch, clock=lambda: now[0])
    assert await cache.get() == "t1"
    now[0] = 3600 - REFRESH_MARGIN - 1
    assert await cache.get() == "t1"
    now[0] = 3600 - REFRESH_MARGIN
    assert await cache.get() == "t2"
    cache.clear()
    assert await cache.get() == "t3"


async def test_falls_back_when_expiry_missing() -> None:
    now = [0.0]

    async def fetch() -> dict[str, Any]:
        return {"token": str(now[0])}

    cache = TokenCache(fetch, clock=lambda: now[0])
    await cache.get()
    now[0] = FALLBACK_LIFETIME - REFRESH_MARGIN
    assert await cache.get() == str(now[0])
