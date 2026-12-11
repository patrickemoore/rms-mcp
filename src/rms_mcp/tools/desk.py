"""Front-desk views: arrivals and departures for a day, and balances owing."""

from datetime import date
from typing import Annotated, Any

import anyio
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import TextContent
from pydantic import Field

from rms_mcp.privacy import account_view, reservation_view
from rms_mcp.tools.common import Ctx, Day, PropertyIds, get_json, reply
from rms_mcp.tools.query import DateField, find, guest_names, staying, window

MAX_ACCOUNTS = 50
PARALLEL = 4  # stays well inside RMS's /reservations* rate limit
WithCancelled = Annotated[bool, Field(description="Also list cancelled and no-show reservations")]
Ids = Annotated[
    list[int],
    Field(min_length=1, max_length=MAX_ACCOUNTS, description="Reservation ids (at most 50)"),
]


async def arrivals(
    ctx: Ctx, day: Day, property_ids: PropertyIds = None, *, with_cancelled: WithCancelled = False
) -> TextContent:
    """List reservations due to arrive on ``day``."""
    return await _on_day(ctx, "arrive", day, property_ids, with_cancelled=with_cancelled)


async def departures(
    ctx: Ctx, day: Day, property_ids: PropertyIds = None, *, with_cancelled: WithCancelled = False
) -> TextContent:
    """List reservations due to depart on ``day``."""
    return await _on_day(ctx, "depart", day, property_ids, with_cancelled=with_cancelled)


async def _on_day(
    ctx: Ctx, kind: DateField, day: date, ids: list[int] | None, *, with_cancelled: bool
) -> TextContent:
    rows = await find(ctx, window(kind, day, day, ids))
    rows = rows if with_cancelled else staying(rows)
    names = guest_names(ctx)
    return reply(
        {
            "date": day,
            "count": len(rows),
            "reservations": [reservation_view(r, guest_names=names) for r in rows],
        }
    )


async def balances_owing(ctx: Ctx, reservation_ids: Ids) -> TextContent:
    """Return balances for up to 50 reservations, largest amount owing first, with a grand total.

    Find ids with search_reservations, in_house or departures first.
    """
    found = await _accounts(ctx, reservation_ids)
    rows = sorted(found.values(), key=lambda r: r["totalOwing"], reverse=True)
    return reply({"total_owing": round(sum(r["totalOwing"] for r in rows), 2), "accounts": rows})


async def _accounts(ctx: Ctx, reservation_ids: list[int]) -> dict[int, dict[str, Any]]:
    """Fetch accounts a few at a time; one failure fails the call with every reason."""
    found: dict[int, dict[str, Any] | str] = {}
    limiter = anyio.Semaphore(PARALLEL)

    async def one(rid: int) -> None:
        async with limiter:
            try:
                found[rid] = _view(rid, await get_json(ctx, f"reservations/{rid}/actualAccount"))
            except ToolError as exc:
                found[rid] = f"reservation {rid}: {exc}"

    async with anyio.create_task_group() as group:
        for rid in dict.fromkeys(reservation_ids):
            group.start_soon(one, rid)
    if failed := [v for v in found.values() if isinstance(v, str)]:
        raise ToolError("; ".join(failed))
    return {k: v for k, v in found.items() if isinstance(v, dict)}


def _view(rid: int, data: object) -> dict[str, Any] | str:
    return account_view(data) | {"reservationId": rid} if isinstance(data, dict) else str(data)
