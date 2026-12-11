"""A tiny in-process stand-in for RMS, served through httpx2's MockTransport."""

import json
from collections.abc import Callable
from typing import Any

import httpx2

from tests.unit.stub_data import ACCOUNT, LISTS, RESERVATIONS

BASE = "https://rms.test"
TOKEN = "tok"


def page(rows: list[dict[str, Any]], request: httpx2.Request) -> list[dict[str, Any]]:
    offset = int(request.url.params.get("offset", 0))
    return rows[offset : offset + int(request.url.params.get("limit", 100))]


def in_window(row: dict[str, Any], body: dict[str, Any]) -> bool:
    if day := body.get("inhouseOnDate"):
        return bool(row["arrivalDate"][:10] <= day[:10] < row["departureDate"][:10])
    for key, field in (("arrive", "arrivalDate"), ("depart", "departureDate")):
        if f"{key}From" in body:
            return bool(body[f"{key}From"] <= row[field] <= body[f"{key}To"])
    return True


def search(request: httpx2.Request) -> list[dict[str, Any]]:
    body = json.loads(request.content)
    props = body.get("propertyIds")
    return page(
        [r for r in RESERVATIONS if in_window(r, body) and (not props or r["propertyId"] in props)],
        request,
    )


def one_reservation(parts: list[str]) -> tuple[int, Any]:
    found = [r for r in RESERVATIONS if str(r["id"]) == parts[1]]
    if not found:
        return 404, {}
    return 200, ACCOUNT | {"reservationId": found[0]["id"]} if len(parts) == 3 else found


def route(request: httpx2.Request) -> tuple[int, Any]:
    parts = request.url.path.strip("/").split("/")
    if parts == ["authToken"]:
        return 200, {"token": TOKEN, "expiryDate": "2099-01-01 00:00:00"}
    if request.headers.get("authtoken") != TOKEN:
        return 401, {"message": "bad token"}
    if parts == ["reservations", "search"]:
        return 200, search(request)
    if parts[0] == "reservations":
        return one_reservation(parts)
    rows = LISTS.get(parts[0], [])
    if parts[0] in {"areas", "categories"} and len(parts) == 1:
        if "propertyId" not in request.url.params:
            return 400, {"message": "propertyId is required."}
        rows = [r for r in rows if str(r["propertyId"]) == request.url.params["propertyId"]]
    return (
        (200, page(rows, request))
        if len(parts) == 1
        else (200, [r for r in rows if str(r["id"]) == parts[1]])
    )


def transport(hook: Callable[[httpx2.Request], None] | None = None) -> httpx2.MockTransport:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if hook:
            hook(request)
        status, body = route(request)
        return httpx2.Response(status, json=body)

    return httpx2.MockTransport(handler)
