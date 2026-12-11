"""Reservation search, one reservation, and one reservation's balances."""

from typing import Annotated, Any

from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import TextContent
from pydantic import Field

from rms_mcp.privacy import account_view, reservation_view
from rms_mcp.tools.common import Ctx, From, PropertyIds, RecordId, To, check_span, get_json, reply
from rms_mcp.tools.query import DateField, Statuses, find, guest_names, window, with_status

Dates = Annotated[DateField, Field(description="Which date the window applies to")]
Offset = Annotated[
    int, Field(ge=0, description="Skip this many matching reservations (for paging)")
]
Limit = Annotated[int, Field(ge=1, le=1000, description="Return at most this many reservations")]


async def search_reservations(  # noqa: PLR0913 - each argument is a separate filter
    ctx: Ctx,
    *,
    dates: Dates,
    from_date: From,
    to_date: To,
    property_ids: PropertyIds = None,
    statuses: Statuses = None,
    offset: Offset = 0,
    limit: Limit = 200,
) -> TextContent:
    """Find reservations by arrive, depart, created, modified or cancelled date.

    Returns a compact shape (ids, dates, status, area, category, rate, payment mode, source) and
    paging fields. ``statuses`` really filters, unlike RMS's own filter.
    """
    check_span(from_date, to_date)
    rows = with_status(await find(ctx, window(dates, from_date, to_date, property_ids)), statuses)
    return reply(_page(rows, offset, limit, names=guest_names(ctx)))


def _page(rows: list[dict[str, Any]], offset: int, limit: int, *, names: bool) -> dict[str, Any]:
    page = [reservation_view(r, guest_names=names) for r in rows[offset : offset + limit]]
    more = offset + limit < len(rows)
    nxt = offset + limit if more else None
    return {
        "total": len(rows),
        "offset": offset,
        "returned": len(page),
        "next_offset": nxt,
        "reservations": page,
    }


async def get_reservation(ctx: Ctx, reservation_id: RecordId) -> TextContent:
    """Return one reservation in the compact shape."""
    data = await get_json(ctx, f"reservations/{reservation_id}", {"modelType": "full"})
    record = data[0] if isinstance(data, list) and data else data
    if not isinstance(record, dict):
        msg = f"No reservation {reservation_id}"
        raise ToolError(msg)
    return reply(reservation_view(record, guest_names=guest_names(ctx)))


async def get_reservation_balance(ctx: Ctx, reservation_id: RecordId) -> TextContent:
    """Return a reservation's balances and totals, with ``totalOwing``, the sum of every balance."""
    data = await get_json(ctx, f"reservations/{reservation_id}/actualAccount")
    if not isinstance(data, dict):
        msg = f"No account for reservation {reservation_id}"
        raise ToolError(msg)
    return reply(account_view(data))
