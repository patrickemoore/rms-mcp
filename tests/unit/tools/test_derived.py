"""Arrivals, departures, in-house, room-nights and balances owing."""

import pytest
from mcp import Client

from tests.conftest import call

pytestmark = pytest.mark.anyio


def ids(result: dict[str, object]) -> list[int]:
    return sorted(r["id"] for r in result["reservations"])  # type: ignore[attr-defined]


async def test_arrivals_skip_cancelled_unless_asked(mcp_client: Client) -> None:
    assert ids(await call(mcp_client, "arrivals", {"day": "2026-03-03"})) == [2, 6]
    every = await call(mcp_client, "arrivals", {"day": "2026-03-03", "with_cancelled": True})
    assert ids(every) == [2, 3, 6]


async def test_departures(mcp_client: Client) -> None:
    assert ids(await call(mcp_client, "departures", {"day": "2026-03-04"})) == [1, 6]


async def test_in_house(mcp_client: Client) -> None:
    found = await call(mcp_client, "in_house", {"day": "2026-03-03"})
    assert (found["date"], ids(found)) == ("2026-03-03", [1, 2, 4, 6])


async def test_room_nights_clip_and_exclude(mcp_client: Client) -> None:
    got = await call(
        mcp_client, "room_nights", {"from_date": "2026-03-02", "to_date": "2026-03-03"}
    )
    # 1: nights of 2nd and 3rd; 2: night of 3rd; 4: long stay, both nights. 3, 5, 6 excluded.
    assert (got["room_nights"], got["reservations"]) == (5, 3)
    assert got["by_status"] == {"Confirmed": 2, "Arrived": 3}
    assert got["by_property"] == {"1": 4, "2": 1}
    assert got["by_category"] == {"Double": 4, "Suite": 1}


async def test_balances_owing_dedupes_and_totals(mcp_client: Client) -> None:
    got = await call(mcp_client, "balances_owing", {"reservation_ids": [2, 1, 2]})
    assert got["total_owing"] == 229.5
    assert [a["reservationId"] for a in got["accounts"]] in ([2, 1], [1, 2])
    assert "404" in await call(mcp_client, "balances_owing", {"reservation_ids": [99]})
