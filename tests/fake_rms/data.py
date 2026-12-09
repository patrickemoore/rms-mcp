"""Invented lookup records shaped like RMS REST API 1.4.48.1 responses. No real properties or people."""

from typing import Any

from tests.fake_rms.pii import LOOKUP

PROPERTIES: list[dict[str, Any]] = [
    {"id": 1, "name": "Example Bay Resort", "code": "EBR", "inactive": False, "timeZoneId": "Example/Standard"},
    {"id": 2, "name": "Sample Hills Holiday Park", "code": "SHP", "inactive": False, "timeZoneId": "Example/Standard"},
    {"id": 3, "name": "Closed Test Lodge", "code": "CTL", "inactive": True, "timeZoneId": "Example/Standard"},
]
for _p in PROPERTIES:
    _p |= {"accountingDate": "2026-03-01 00:00:00", "rmsClientId": 5000, "useSecondaryCurrency": "useDefault"}


def _area(area_id: int, name: str, category_id: int, property_id: int) -> dict[str, Any]:
    return {
        "id": area_id,
        "name": name,
        "categoryId": category_id,
        "propertyId": property_id,
        "cleanStatus": "Vacant Clean",
        "description": f"Area {name}",
        "extension": "100",
        "guestDescription": "",
        "inactive": False,
        "interconnecting": False,
        "keyNo1": "K1",
        "keyNo2": "K2",
        "maxOccupants": 4,
    }


AREAS: list[dict[str, Any]] = [
    _area(11, "101", 21, 1),
    _area(12, "102", 21, 1),
    _area(13, "103", 22, 1),
    _area(14, "104", 22, 1),
    _area(15, "Site A1", 23, 2),
    _area(16, "Site A2", 23, 2),
    *(_area(100 + n, f"Site B{n}", 23, 2) for n in range(1, 31)),
]
CATEGORIES: list[dict[str, Any]] = [
    {"id": 21, "name": "Standard Room", "propertyId": 1, "numberOfAreas": 2, "inactive": False},
    {"id": 22, "name": "Family Cabin", "propertyId": 1, "numberOfAreas": 2, "inactive": False},
    {"id": 23, "name": "Powered Site", "propertyId": 2, "numberOfAreas": 32, "inactive": False},
]
for _c in CATEGORIES:
    _c |= {"categoryClass": "Accommodation", "longDescription": "", "allowBookingByCategory": True, **LOOKUP}

BILL_TO = {"account1": "Guest", "account2": "Guest", "phone": "Guest", "electricty": "Guest", "gas": "Guest"}
PAYMENT_MODES: list[dict[str, Any]] = [
    {"id": 1, "code": "GST", "description": "Guest pays", "inactive": False, "billTo": BILL_TO},
    {"id": 2, "code": "CO", "description": "Company pays accommodation", "inactive": False, "billTo": BILL_TO},
]
MARKET_SEGMENTS: list[dict[str, Any]] = [
    {"id": 31, "name": "Leisure", "code": "LEI", "inactive": False, "shortDescription": "Leisure"},
    {"id": 32, "name": "Corporate", "code": "COR", "inactive": False, "shortDescription": "Corporate"},
]
BOOKING_SOURCES: list[dict[str, Any]] = [
    {"id": 41, "name": "Direct", "code": "DIR", "inactive": False},
    {"id": 42, "name": "Online Agent", "code": "OTA", "inactive": False, **LOOKUP},
]
