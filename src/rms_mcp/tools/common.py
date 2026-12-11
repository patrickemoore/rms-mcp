"""Shared pieces for tool modules."""

import json
from datetime import date
from typing import Annotated, Any

from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import TextContent
from pydantic import Field

from rms_mcp.rms import RmsClient, RmsError
from rms_mcp.rms.client import Params
from rms_mcp.rms.paging import collect

Ctx = Context[RmsClient, Any]
Day = Annotated[date, Field(description="Date as YYYY-MM-DD (property local time)")]
From = Annotated[date, Field(description="Start date (inclusive), YYYY-MM-DD")]
To = Annotated[date, Field(description="End date (inclusive), YYYY-MM-DD")]
RecordId = Annotated[int, Field(ge=1, description="RMS record id")]
PropertyId = Annotated[
    int | None, Field(ge=1, description="Only this property; omit for every property")
]
PropertyIds = Annotated[
    list[int] | None,
    Field(
        description=(
            "Only these property ids (see list_properties); "
            "omit for every property the credential sees"
        )
    ),
]


def rms(ctx: Ctx) -> RmsClient:
    """Return the RMS client created for this server run."""
    return ctx.request_context.lifespan_context


async def get_json(ctx: Ctx, path: str, params: Params | None = None) -> Any:  # noqa: ANN401 - raw JSON
    """GET from RMS, turning failures into tool errors the model can read."""
    try:
        return await rms(ctx).get(path, params)
    except RmsError as exc:
        raise ToolError(str(exc)) from exc


async def get_all(ctx: Ctx, path: str, params: Params | None = None) -> list[dict[str, Any]]:
    """GET every page of a list endpoint, up to the operator's record cap."""
    client = rms(ctx)
    try:
        return await collect(
            lambda page: client.get(path, page), params or {}, client.settings.max_records
        )
    except RmsError as exc:
        raise ToolError(str(exc)) from exc


async def search_all(
    ctx: Ctx, path: str, body: dict[str, Any], params: Params | None = None
) -> list[dict[str, Any]]:
    """POST a search and collect every page, up to the operator's record cap."""
    client = rms(ctx)
    try:
        return await collect(
            lambda page: client.search(path, body, page), params or {}, client.settings.max_records
        )
    except RmsError as exc:
        raise ToolError(str(exc)) from exc


async def per_property(ctx: Ctx, path: str, property_id: int | None) -> list[dict[str, Any]]:
    """List ``path`` (lite model) for one property, or each in turn (RMS needs ``propertyId``)."""
    if property_id is not None:
        ids = [property_id]
    else:
        ids = [
            p["id"] for p in await get_json(ctx, "properties", {"modelType": "basic"}) if "id" in p
        ]
    return [
        row
        for pid in ids
        for row in await get_all(ctx, path, {"modelType": "lite", "propertyId": pid})
    ]


def check_span(from_date: date, to_date: date) -> None:
    """Refuse a window that ends before it starts."""
    if to_date < from_date:
        msg = f"to_date {to_date} is before from_date {from_date}"
        raise ToolError(msg)


def reply(data: Any) -> TextContent:  # noqa: ANN401 - any JSON
    """Hand already-filtered JSON to the model as one compact text block."""
    return TextContent(type="text", text=json.dumps(data, separators=(",", ":"), default=str))
