"""Lookup tools return allowlisted fields only."""

import pytest
from mcp import Client

from tests.conftest import call

pytestmark = pytest.mark.anyio


async def test_properties(mcp_client: Client) -> None:
    assert await call(mcp_client, "list_properties") == [
        {"id": 1, "name": "North", "code": "N"},
        {"id": 2, "name": "South", "inactive": False},
    ]


async def test_areas_page_through_and_drop_keys(mcp_client: Client) -> None:
    rows = await call(mcp_client, "list_areas", {"property_id": 1})
    assert len(rows) == 7
    assert rows[0] == {"id": 11, "name": "Room 1", "propertyId": 1, "categoryId": 21}


async def test_categories_and_lookups(mcp_client: Client) -> None:
    assert await call(mcp_client, "list_categories") == [
        {"id": 21, "name": "Double", "propertyId": 1}
    ]
    assert await call(mcp_client, "list_payment_modes") == [
        {"id": 31, "code": "GA", "description": "Guest pays"}
    ]
    assert await call(mcp_client, "list_market_segments") == [{"id": 41, "name": "Leisure"}]
    assert await call(mcp_client, "list_booking_sources") == [
        {"id": 51, "name": "Direct", "code": "D"}
    ]
