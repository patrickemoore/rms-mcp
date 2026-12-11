"""End to end: ``python -m rms_mcp`` over stdio, with real HTTP to a fake RMS process."""

import json
from collections.abc import Iterator
from typing import Any

import pytest
from mcp import Client

from tests.e2e.helpers import fake_rms, fake_state, stdio_params

pytestmark = pytest.mark.anyio
WEEK = {"dates": "arrive", "from_date": "2026-03-01", "to_date": "2026-03-08", "property_ids": [1]}


@pytest.fixture(scope="module")
def origin() -> Iterator[str]:
    with fake_rms() as url:
        yield url


async def _call(client: Client, tool: str, args: dict[str, Any] | None = None) -> Any:
    result = await client.call_tool(tool, args or {})
    if result.structured_content is not None:
        return result.structured_content
    text = result.content[0].text  # type: ignore[union-attr]
    return text if result.is_error else json.loads(text)


async def test_tools_answer_and_nothing_is_written(origin: str) -> None:
    before = fake_state(origin)["auth_calls"]
    async with Client(stdio_params(RMS_BASE_URL=origin)) as client:
        names = {t.name for t in (await client.list_tools()).tools}
        assert {"list_properties", "search_reservations", "get_reservation_balance"} <= names
        assert "Example Bay Resort" in json.dumps(await _call(client, "list_properties"))
        assert "1001" in json.dumps(await _call(client, "search_reservations", WEEK))
        assert "120.5" in json.dumps(
            await _call(client, "get_reservation_balance", {"reservation_id": 1001})
        )
    state = fake_state(origin)
    assert state["writes"] == []
    assert state["auth_calls"] == before + 1, "the token should be fetched once and reused"


async def test_bad_credentials_give_a_clear_error(origin: str) -> None:
    async with Client(stdio_params(RMS_BASE_URL=origin, RMS_AGENT_PASSWORD="wrong")) as client:
        result = await client.call_tool("list_properties", {})
    assert result.is_error
    assert "401" in str(result.content) or "credential" in str(result.content).lower()
