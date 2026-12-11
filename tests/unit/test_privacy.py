"""No personal data leaves through any tool, and guest names need the operator's switch."""

from typing import Any

import pytest
from mcp import Client

from rms_mcp.privacy import account_view, day, reservation_view
from rms_mcp.server import build_server
from tests.conftest import make_rms
from tests.unit.stub_data import ACCOUNT, LEAK, RESERVATIONS

pytestmark = pytest.mark.anyio
DAY = {"day": "2026-03-03"}
CALLS: list[tuple[str, dict[str, Any]]] = [
    ("list_properties", {}),
    ("list_areas", {}),
    ("list_categories", {}),
    ("list_payment_modes", {}),
    ("list_market_segments", {}),
    ("list_booking_sources", {}),
    ("get_reservation", {"reservation_id": 1}),
    (
        "search_reservations",
        {"dates": "arrive", "from_date": "2026-02-01", "to_date": "2026-03-31"},
    ),
    ("get_reservation_balance", {"reservation_id": 1}),
    ("arrivals", DAY),
    ("departures", DAY),
    ("in_house", DAY),
    ("room_nights", {"from_date": "2026-03-01", "to_date": "2026-03-09"}),
    ("balances_owing", {"reservation_ids": [1]}),
    ("search", {"query": "o"}),
    ("fetch", {"id": "reservation:1"}),
    ("fetch", {"id": "property:1"}),
]


@pytest.mark.parametrize(("tool", "args"), CALLS)
async def test_no_tool_leaks_personal_data(
    mcp_client: Client, tool: str, args: dict[str, Any]
) -> None:
    result = await mcp_client.call_tool(tool, args)
    text = str(result.content) + str(result.structured_content)
    assert not result.is_error, text
    assert LEAK not in text
    assert "Ada" not in text
    assert "990001" not in text


async def test_guest_names_only_with_operator_switch() -> None:
    async with Client(build_server(lambda: make_rms(guest_names=True))) as client:
        result = await client.call_tool("get_reservation", {"reservation_id": 1})
    assert "Ada" in str(result.content)
    assert LEAK not in str(result.content)


def test_views() -> None:
    assert reservation_view(RESERVATIONS[0], guest_names=False)["departureDate"] == "2026-03-04"
    assert account_view(ACCOUNT)["totalOwing"] == 114.75
    assert account_view({})["totalOwing"] == 0
    assert (day("2026-03-01T00:00:00"), day("soon"), day(7)) == ("2026-03-01", "soon", 7)
