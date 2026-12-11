"""Handlers for the RMS data endpoints this project reads."""

from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from tests.fake_rms import data, models, records, search

LOOKUPS: dict[str, list[dict[str, Any]]] = {
    "paymentModes": data.PAYMENT_MODES,
    "marketSegments": data.MARKET_SEGMENTS,
    "bookingSources": data.BOOKING_SOURCES,
}
BY_PROPERTY = {"areas": data.AREAS, "categories": data.CATEGORIES}
MAX_LIMIT, MAX_SEARCH_LIMIT = 500, 5000


def error(message: str, status: int) -> JSONResponse:
    """An error body in RMS's shape."""
    return JSONResponse({"Message": message}, status_code=status)


def _page(rows: list[Any], request: Request, cap: int) -> list[Any] | None:
    """Apply limit/offset (default 100/0); None when the limit is out of range."""
    limit = int(request.query_params.get("limit", "100"))
    offset = int(request.query_params.get("offset", "0"))
    if not 1 <= limit <= cap or offset < 0:
        return None
    return rows[offset : offset + limit]


def _model(request: Request) -> str:
    return request.query_params.get("modelType", "basic")


def lookup(request: Request, kind: str) -> Response:
    """GET /properties, /areas, /categories, /paymentModes, /marketSegments or /bookingSources."""
    if kind == "properties":
        return JSONResponse([models.lookup(kind, p, _model(request)) for p in data.PROPERTIES])
    rows = LOOKUPS.get(kind)
    if rows is None:
        prop = request.query_params.get("propertyId")
        if not prop:
            return error("propertyId is required.", 400)
        rows = [
            models.lookup(kind, r, _model(request))
            for r in BY_PROPERTY[kind]
            if str(r["propertyId"]) == prop
        ]
    page = _page(rows, request, MAX_LIMIT)
    return error("limit must be between 1 and 500", 400) if page is None else JSONResponse(page)


async def reservation_search(request: Request) -> Response:
    """POST /reservations/search."""
    body = await request.json()
    if not isinstance(body, dict) or not search.has_filter(body):
        return error("Invalid request. At least one request value is required.", 400)
    found = search.matching(records.RESERVATIONS, body)
    page = _page(found, request, MAX_SEARCH_LIMIT)
    if page is None:
        return error("limit out of range", 400)
    return JSONResponse([models.reservation(r, _model(request)) for r in page])


def reservation(request: Request, raw_id: str, part: str) -> Response:
    """GET /reservations/{id} (an array of one per the spec) or /reservations/{id}/actualAccount."""
    found = next(
        (r for r in records.RESERVATIONS if raw_id.isdigit() and r["id"] == int(raw_id)), None
    )
    if found is None:
        return error("Reservation not found", 404)
    if part == "actualAccount":
        return JSONResponse(records.account(found))
    if part:
        return error("Not found", 404)
    return JSONResponse([models.reservation(found, _model(request))])
