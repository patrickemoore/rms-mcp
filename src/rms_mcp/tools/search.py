"""``search`` and ``fetch``, the pair ChatGPT connectors and deep research expect."""

import json
from typing import Annotated, Any

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from rms_mcp.privacy import AREA, CATEGORY, PROPERTY, account_view, many, reservation_view
from rms_mcp.tools.common import Ctx, get_json, per_property, rms
from rms_mcp.tools.query import guest_names

LISTS = {
    "property": ("properties", PROPERTY),
    "category": ("categories", CATEGORY),
    "area": ("areas", AREA),
}


async def search(ctx: Ctx, query: Annotated[str, Field(min_length=1)]) -> dict[str, Any]:
    """Find properties, categories (room types) and areas (rooms) by name, or a reservation by id.

    Returns ids such as ``area:12`` or ``reservation:345`` that ``fetch`` accepts.
    """
    needle = query.strip().casefold()
    results = (
        [_hit(ctx, "reservation", int(needle), f"Reservation {needle}")] if needle.isdigit() else []
    )
    for kind, (path, fields) in LISTS.items():
        rows = (
            await get_json(ctx, path, {"modelType": "basic"})
            if kind == "property"
            else await per_property(ctx, path, None)
        )
        results += [_hit(ctx, kind, r["id"], str(r["name"])) for r in many(rows, fields)
                    if "id" in r and needle in str(r.get("name", "")).casefold()]  # fmt: skip
    return {"results": results}


def _hit(ctx: Ctx, kind: str, rid: int, title: str) -> dict[str, str]:
    return {"id": f"{kind}:{rid}", "title": title, "url": _url(ctx, kind, rid)}


def _url(ctx: Ctx, kind: str, rid: int) -> str:
    path = "reservations" if kind == "reservation" else LISTS[kind][0]
    return f"{rms(ctx).settings.base_url or 'rms'}/{path}/{rid}"


async def fetch(
    ctx: Ctx,
    id: Annotated[str, Field(description="An id from search")],  # noqa: A002
) -> dict[str, Any]:
    """Return the record for an id from ``search``; a reservation includes its balances."""
    kind, _, raw = id.partition(":")
    if kind not in {*LISTS, "reservation"} or not raw.isdigit():
        msg = f"Unknown id {id!r}; expected property:N, category:N, area:N or reservation:N"
        raise ToolError(msg)
    record = await _record(ctx, kind, int(raw))
    title = str(record.get("name") or id)
    text = json.dumps(record, separators=(",", ":"))
    return {
        "id": id,
        "title": title,
        "text": text,
        "url": _url(ctx, kind, int(raw)),
        "metadata": {"kind": kind},
    }


async def _record(ctx: Ctx, kind: str, rid: int) -> dict[str, Any]:
    if kind == "reservation":
        data = await get_json(ctx, f"reservations/{rid}", {"modelType": "full"})
        rows = data if isinstance(data, list) else [data]
        if not rows or not isinstance(rows[0], dict):
            raise ToolError(f"No reservation {rid}")  # noqa: EM102, TRY003
        account = await get_json(ctx, f"reservations/{rid}/actualAccount")
        balances = account_view(account) if isinstance(account, dict) else {}
        return reservation_view(rows[0], guest_names=guest_names(ctx)) | {"balances": balances}
    path, fields = LISTS[kind]
    found = many(await get_json(ctx, f"{path}/{rid}", {"modelType": "lite"}), fields)
    if not found:
        raise ToolError(f"No {kind} {rid}")  # noqa: EM102, TRY003
    return found[0]
