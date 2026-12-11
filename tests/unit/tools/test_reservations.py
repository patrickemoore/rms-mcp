"""Reservation search, single reservation and balances."""

from typing import Any

import pytest
from mcp import Client

from tests.conftest import call

pytestmark = pytest.mark.anyio
WINDOW = {"dates": "arrive", "from_date": "2026-03-01", "to_date": "2026-03-03"}


async def test_search_compact_shape(mcp_client: Client) -> None:
    found = await call(mcp_client, "search_reservations", WINDOW)
    assert (found["total"], found["next_offset"]) == (5, None)
    first = found["reservations"][0]
    assert first["arrivalDate"] == "2026-03-01"
    assert "guestSurname" not in first
    assert "cancelledDate" not in first


async def test_status_filter_really_filters(mcp_client: Client) -> None:
    found = await call(
        mcp_client, "search_reservations", WINDOW | {"statuses": ["noshow", "Cancelled"]}
    )
    assert sorted(r["id"] for r in found["reservations"]) == [3, 5]


async def test_paging_and_properties(mcp_client: Client) -> None:
    found = await call(
        mcp_client, "search_reservations", WINDOW | {"limit": 2, "offset": 1, "property_ids": [1]}
    )
    assert (found["total"], found["returned"], found["offset"], found["next_offset"]) == (
        4,
        2,
        1,
        3,
    )


async def test_reversed_window_is_refused(mcp_client: Client) -> None:
    text = await call(mcp_client, "search_reservations", WINDOW | {"from_date": "2026-03-05"})
    assert "before from_date" in text


async def test_get_reservation_and_missing(mcp_client: Client) -> None:
    one: dict[str, Any] = await call(mcp_client, "get_reservation", {"reservation_id": 2})
    assert (one["id"], one["status"], one["categoryName"]) == (2, "Arrived", "Suite")
    assert "404" in await call(mcp_client, "get_reservation", {"reservation_id": 99})


async def test_balance(mcp_client: Client) -> None:
    acct = await call(mcp_client, "get_reservation_balance", {"reservation_id": 1})
    assert acct == {
        "reservationId": 1,
        "accountId": 501,
        "currencyCode": "AUD",
        "arBalance": 10.5,
        "accommodationBalance": 100,
        "extrasBalance": 4.25,
        "totalOwing": 114.75,
    }
