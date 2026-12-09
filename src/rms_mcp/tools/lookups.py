"""Properties, rooms and the lookup tables reservations refer to."""

from mcp_types import TextContent

from rms_mcp.privacy import AREA, CATEGORY, LOOKUP, PAYMENT_MODE, PROPERTY, many
from rms_mcp.tools.common import Ctx, PropertyId, get_all, get_json, reply


async def list_properties(ctx: Ctx) -> TextContent:
    """List the properties this RMS credential can read, with ids, codes and time zones."""
    return reply(many(await get_json(ctx, "properties", {"modelType": "basic"}), PROPERTY))


async def list_areas(ctx: Ctx, property_id: PropertyId = None) -> TextContent:
    """List areas (rooms, sites, units) with their category, clean status and capacity."""
    rows = await get_all(ctx, "areas", {"modelType": "lite", "propertyId": property_id})
    return reply(many(rows, AREA))


async def list_categories(ctx: Ctx, property_id: PropertyId = None) -> TextContent:
    """List categories (room, site or unit types) with how many areas each has."""
    rows = await get_all(ctx, "categories", {"modelType": "lite", "propertyId": property_id})
    return reply(many(rows, CATEGORY))


async def list_payment_modes(ctx: Ctx) -> TextContent:
    """List payment modes (who pays, the billing arrangement) by id, code and description."""
    return reply(many(await get_all(ctx, "paymentModes"), PAYMENT_MODE))


async def list_market_segments(ctx: Ctx) -> TextContent:
    """List market segments reservations are tagged with."""
    return reply(many(await get_all(ctx, "marketSegments"), LOOKUP))


async def list_booking_sources(ctx: Ctx) -> TextContent:
    """List booking sources (channels such as direct, OTA or phone)."""
    return reply(many(await get_all(ctx, "bookingSources"), LOOKUP))
