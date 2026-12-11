"""Derived figures: who is in house, and room-nights over a period."""

from collections import Counter
from datetime import date
from typing import Any

from mcp_types import TextContent

from rms_mcp.privacy import reservation_view
from rms_mcp.tools.common import Ctx, Day, From, PropertyIds, To, check_span, reply
from rms_mcp.tools.query import (
    find,
    guest_names,
    in_house_body,
    nights_within,
    stay,
    staying,
    window,
)

NOT_SOLD = frozenset({"maintenance", "blocking", "roommoveheader"})


async def staying_on(ctx: Ctx, day: date, property_ids: list[int] | None) -> list[dict[str, Any]]:
    """Reservations (not cancelled or no-show) whose stay covers the night of ``day``.

    Same-day arrivals are fetched separately, in case RMS reads ``inhouseOnDate`` as midnight.
    """
    rows = {r.get("id"): r for r in await find(ctx, in_house_body(day, property_ids))}
    rows |= {
        r.get("id"): r for r in await find(ctx, window("arrive", day, day, property_ids))
    }  # same-day arrivals
    return [
        r for r in staying(list(rows.values())) if (span := stay(r)) and span[0] <= day < span[1]
    ]


async def in_house(ctx: Ctx, day: Day, property_ids: PropertyIds = None) -> TextContent:
    """List reservations staying on the night of ``day`` (arrived on or before, leaving after)."""
    rows = await staying_on(ctx, day, property_ids)
    names = guest_names(ctx)
    return reply(
        {
            "date": day,
            "count": len(rows),
            "reservations": [reservation_view(r, guest_names=names) for r in rows],
        }
    )


async def room_nights(
    ctx: Ctx, from_date: From, to_date: To, property_ids: PropertyIds = None
) -> TextContent:
    """Count room-nights sold for the nights of ``from_date`` to ``to_date`` inclusive.

    Each stay is clipped to the period. Cancelled, no-show, maintenance and blocking
    reservations are left out. Occupancy % is not available: RMS's reporting module has no
    reliable room count.
    """
    check_span(from_date, to_date)
    rows = {r.get("id"): r for r in await staying_on(ctx, from_date, property_ids)}
    rows |= {
        r.get("id"): r
        for r in staying(await find(ctx, window("arrive", from_date, to_date, property_ids)))
    }
    sold = [
        r for r in rows.values() if str(r.get("reservationType") or "").casefold() not in NOT_SOLD
    ]
    return reply(_tally(sold, from_date, to_date))


def _tally(rows: list[dict[str, Any]], first: date, last: date) -> dict[str, Any]:
    by_property: Counter[str] = Counter()
    by_category: Counter[str] = Counter()
    by_status: Counter[str] = Counter()
    for row in rows:
        nights = nights_within(row, first, last)
        by_property[str(row.get("propertyId"))] += nights
        by_category[str(row.get("categoryName") or row.get("categoryId"))] += nights
        by_status[str(row.get("status"))] += nights
    total = sum(by_status.values())
    counts = {
        "by_property": dict(by_property),
        "by_category": dict(by_category),
        "by_status": dict(by_status),
    }
    return {"from": first, "to": last, "room_nights": total, "reservations": len(rows), **counts}
