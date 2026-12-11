"""Build reservation searches and filter what RMS sends back."""

from datetime import date, timedelta
from typing import Annotated, Any, Literal

from pydantic import Field

from rms_mcp.tools.common import Ctx, rms, search_all

DateField = Literal["arrive", "depart", "created", "modified", "cancelled"]
WINDOWS: dict[str, tuple[str, str]] = {
    "arrive": ("arriveFrom", "arriveTo"),
    "depart": ("departFrom", "departTo"),
    "created": ("createdFrom", "createdTo"),
    "modified": ("modifiedFrom", "modifiedTo"),
    "cancelled": ("cancelledFrom", "cancelledTo"),
}
NOT_STAYING = frozenset({"cancelled", "noshow"})
Statuses = Annotated[
    list[str] | None,
    Field(
        description=(
            "Only these statuses, e.g. ['Arrived','Confirmed']. Case and spaces are ignored."
        )
    ),
]


def window(
    field: DateField, from_date: date, to_date: date, property_ids: list[int] | None
) -> dict[str, Any]:
    """Build a search body for one date window, whole days in property local time."""
    start, end = WINDOWS[field]
    return {start: f"{from_date}T00:00:00", end: f"{to_date}T23:59:59", **_props(property_ids)}


def in_house_body(day: date, property_ids: list[int] | None) -> dict[str, Any]:
    """Build a search body for reservations staying on ``day``."""
    return {"inhouseOnDate": f"{day}T00:00:00", **_props(property_ids)}


def _props(property_ids: list[int] | None) -> dict[str, Any]:
    return {"propertyIds": property_ids} if property_ids else {}


async def find(ctx: Ctx, body: dict[str, Any]) -> list[dict[str, Any]]:
    """Run a reservation search with the full model and collect every page."""
    return await search_all(ctx, "reservations/search", body, {"modelType": "full"})


def norm(status: object) -> str:
    """``No Show`` and ``noshow`` compare equal."""
    return str(status or "").replace(" ", "").casefold()


def with_status(rows: list[dict[str, Any]], statuses: list[str] | None) -> list[dict[str, Any]]:
    """Keep rows whose status is listed. RMS ignores its own status filter, so this runs here."""
    if not statuses:
        return rows
    wanted = {norm(s) for s in statuses}
    return [r for r in rows if norm(r.get("status")) in wanted]


def staying(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Drop cancelled and no-show reservations."""
    return [r for r in rows if norm(r.get("status")) not in NOT_STAYING]


def stay(row: dict[str, Any]) -> tuple[date, date] | None:
    """Return the ``[arrival, departure)`` nights of a stay, or None if dates are unusable."""
    try:
        start = date.fromisoformat(str(row.get("arrivalDate"))[:10])
        end = date.fromisoformat(str(row.get("departureDate"))[:10])
    except ValueError:
        return None
    return (start, end) if end > start else None


def nights_within(row: dict[str, Any], first: date, last: date) -> int:
    """Nights of the stay that fall on ``first`` to ``last`` inclusive."""
    span = stay(row)
    if span is None:
        return 0
    start, end = max(span[0], first), min(span[1], last + timedelta(days=1))
    return max(0, (end - start).days)


def guest_names(ctx: Ctx) -> bool:
    """Whether the operator turned guest names on."""
    return rms(ctx).settings.guest_names
