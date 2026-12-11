"""search and fetch for ChatGPT-style connectors."""

import json

import pytest
from mcp import Client

from tests.conftest import call

pytestmark = pytest.mark.anyio


async def test_search_by_name_and_id(mcp_client: Client) -> None:
    hits = (await call(mcp_client, "search", {"query": "room 1"}))["results"]
    assert {h["id"] for h in hits} == {"area:11"}
    hits = (await call(mcp_client, "search", {"query": "2"}))["results"]
    assert hits[0] == {
        "id": "reservation:2",
        "title": "Reservation 2",
        "url": "https://rms.test/reservations/2",
    }


async def test_fetch_reservation_includes_balances(mcp_client: Client) -> None:
    got = await call(mcp_client, "fetch", {"id": "reservation:1"})
    record = json.loads(got["text"])
    assert record["balances"]["totalOwing"] == 114.75
    assert got["metadata"] == {"kind": "reservation"}


async def test_fetch_lookup_and_errors(mcp_client: Client) -> None:
    got = await call(mcp_client, "fetch", {"id": "category:21"})
    assert (got["title"], json.loads(got["text"])["propertyId"]) == ("Double", 1)
    assert "Unknown id" in await call(mcp_client, "fetch", {"id": "guest:1"})
    assert "No area 99" in await call(mcp_client, "fetch", {"id": "area:99"})
    assert "404" in await call(mcp_client, "fetch", {"id": "reservation:99"})
