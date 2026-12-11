"""Register every tool with read-only annotations."""

from collections.abc import Callable
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations

from rms_mcp.tools import desk, lookups, reservations, search, stays

READ_ONLY = ToolAnnotations(
    read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True
)

TOOLS: tuple[Callable[..., Any], ...] = (
    lookups.list_properties,
    lookups.list_areas,
    lookups.list_categories,
    lookups.list_payment_modes,
    lookups.list_market_segments,
    lookups.list_booking_sources,
    reservations.search_reservations,
    reservations.get_reservation,
    reservations.get_reservation_balance,
    desk.arrivals,
    desk.departures,
    desk.balances_owing,
    stays.in_house,
    stays.room_nights,
    search.search,
    search.fetch,
)


def register_all(server: MCPServer[Any]) -> None:
    """Add every tool to ``server``."""
    for fn in TOOLS:
        server.add_tool(fn, annotations=READ_ONLY)
