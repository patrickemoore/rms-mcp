"""Invented RMS records. Every personal value contains LEAK so tests can prove none escapes."""

from typing import Any

LEAK = "LEAK"
PII = {
    "guestEmail": f"{LEAK}@example.com",
    "guestPhone": f"{LEAK}-0400",
    "notes": f"{LEAK} note",
    "cardId": f"{LEAK}-card",
    "preAuthCode": f"{LEAK}-auth",
    "userDefined1": f"{LEAK}-custom",
    "otaNotes": f"{LEAK} ota",
    "housekeepingNote": f"{LEAK} hk",
    "guestId": 990001,
}


FIXED = {
    "propertyId": 1,
    "areaId": 11,
    "areaName": "Room 1",
    "categoryId": 21,
    "categoryName": "Double",
    "rateTypeName": "Rack",
    "paymentModeId": 31,
    "reservationType": "Normal",
    "guestGiven": "Ada",
    "guestSurname": "Guest",
    "cancelledDate": None,
}


def reservation(
    rid: int, arrive: str, depart: str, status: str = "Confirmed", **extra: Any
) -> dict[str, Any]:
    """A full-model reservation with guest PII mixed in."""
    dates = {"arrivalDate": f"{arrive}T14:00:00", "departureDate": f"{depart}T10:00:00"}
    base = {"id": rid, "status": status, **FIXED, **dates, "accountId": 500 + rid}
    return base | PII | extra


RESERVATIONS = [
    reservation(1, "2026-03-01", "2026-03-04", cancelledDate="1900-01-01T00:00:00"),
    reservation(2, "2026-03-03", "2026-03-05", "Arrived", categoryName="Suite", propertyId=2),
    reservation(3, "2026-03-03", "2026-03-06", "Cancelled"),
    reservation(4, "2026-02-20", "2026-03-10", "Arrived", longTerm=True),
    reservation(5, "2026-03-02", "2026-03-04", "No Show"),
    reservation(6, "2026-03-03", "2026-03-04", "Confirmed", reservationType="Maintenance"),
]
ACCOUNT = {
    "accountId": 501,
    "currencyCode": "AUD",
    "arBalance": 10.5,
    "accommodationBalance": 100,
    "extrasBalance": 4.25,
    "discountReason": f"{LEAK} reason",
    "taxExemption": f"{LEAK}",
}
LISTS: dict[str, list[dict[str, Any]]] = {
    "properties": [
        {"id": 1, "name": "North", "code": "N", "email": f"{LEAK}@x.test", "abn": LEAK},
        {"id": 2, "name": "South", "mobile": LEAK, "inactive": False},
    ],
    "areas": [
        {
            "id": 10 + i,
            "name": f"Room {i}",
            "propertyId": 1,
            "categoryId": 21,
            "keyNo1": LEAK,
            "addressLine1": LEAK,
        }
        for i in range(1, 8)
    ],
    "categories": [
        {"id": 21, "name": "Double", "propertyId": 1, "longDescription": LEAK, "userDefined1": LEAK}
    ],
    "paymentModes": [
        {"id": 31, "code": "GA", "description": "Guest pays", "billTo": {"phone": LEAK}}
    ],
    "marketSegments": [{"id": 41, "name": "Leisure", "shortDescription": LEAK}],
    "bookingSources": [{"id": 51, "name": "Direct", "code": "D"}],
}
