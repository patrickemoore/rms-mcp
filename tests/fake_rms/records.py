"""Invented reservations and their accounts, in RMS's full model, with planted personal data.

The core week is 2026-03-02 to 2026-03-08. Bulk reservations in April give paging something to page.
"""

from typing import Any

from tests.fake_rms.pii import ACCOUNT, DOCUMENTED, UNDOCUMENTED, guest_name

AREA_NAMES = {11: "101", 12: "102", 13: "103", 14: "104", 15: "Site A1", 16: "Site A2"}
AREA_PROPERTY = {11: 1, 12: 1, 13: 1, 14: 1, 15: 2, 16: 2}
CATEGORY_OF = {11: (21, "Standard Room"), 12: (21, "Standard Room"), 13: (22, "Family Cabin"), 14: (22, "Family Cabin")}
DEFAULTS: dict[str, Any] = {
    "rateTypeId": 61,
    "rateTypeName": "Best Available",
    "paymentModeId": 1,
    "bookingSourceId": 41,
    "bookingSourceName": "Direct",
    "marketSegmentId": 31,
    "subMarketSegmentId": 0,
    "groupReservationId": 0,
    "longTerm": False,
    "adults": 2,
    "children": 0,
    "infants": 0,
    "createdDate": "2026-02-01 09:00:00",
    "modifiedDate": "2026-02-01 09:00:00",
    "cancelledDate": "1900-01-01 00:00:00",
}


def _stay(rid: int, area: int, arrive: str, depart: str, status: str) -> dict[str, Any]:
    category_id, category_name = CATEGORY_OF.get(area, (23, "Powered Site"))
    return {
        "id": rid,
        "accountId": rid + 50000,
        "guestId": rid + 70000,
        "propertyId": AREA_PROPERTY.get(area, 2),
        "areaId": area,
        "areaName": AREA_NAMES.get(area, f"Site B{area - 100}"),
        "categoryId": category_id,
        "categoryName": category_name,
        "arrivalDate": f"{arrive} 14:00:00",
        "departureDate": f"{depart} 10:00:00",
        "status": status,
        **DEFAULTS,
        **guest_name(rid),
        **DOCUMENTED,
        **UNDOCUMENTED,
    }


RESERVATIONS: list[dict[str, Any]] = [
    _stay(1001, 11, "2026-03-01", "2026-03-04", "Arrived"),
    _stay(1002, 12, "2026-03-02", "2026-03-05", "Arrived"),
    _stay(1003, 13, "2026-03-04", "2026-03-08", "Confirmed"),
    _stay(1004, 14, "2026-03-03", "2026-03-06", "Cancelled") | {"cancelledDate": "2026-02-20 11:30:00"},
    _stay(1005, 11, "2026-03-04", "2026-03-05", "NoShow"),
    _stay(1006, 15, "2026-01-10", "2026-06-30", "Arrived") | {"longTerm": True, "paymentModeId": 2},
    _stay(1007, 16, "2026-03-06", "2026-03-09", "Unconfirmed") | {"groupReservationId": 500, "marketSegmentId": 32},
    _stay(1008, 12, "2026-02-25", "2026-03-02", "Departed")
    | {"bookingSourceId": 42, "bookingSourceName": "Online Agent"},
    *(
        _stay(2000 + n, 101 + n % 30, f"2026-04-{1 + n % 28:02d}", f"2026-04-{2 + n % 28:02d}", "Confirmed")
        for n in range(620)
    ),
]

ZERO = ("arBalance", "accommodationBalance", "electricityBalance", "gasBalance", "waterBalance")
ZERO_MORE = ("phoneBalance", "internetBalance", "extrasBalance", "deposit", "secondDeposit", "tax", "discountAmount")
OWING: dict[int, dict[str, float]] = {
    1001: {"arBalance": 120.5, "accommodationBalance": 300.0, "extrasBalance": 15.25},
    1006: {"accommodationBalance": 2400.0, "electricityBalance": 88.4, "waterBalance": 12.0, "phoneBalance": 5.0},
    1002: {"accommodationBalance": -50.0},
}


def account(reservation: dict[str, Any]) -> dict[str, Any]:
    """The actualAccount body for one reservation."""
    rid = int(reservation["id"])
    base = dict.fromkeys(ZERO + ZERO_MORE, 0.0) | {"reservationId": rid, "accountId": reservation["accountId"]}
    extra = {"currencyCode": "AUD", "totalRate": 450.0, "baseRate": 150.0, "discountName": "", **ACCOUNT}
    return base | extra | OWING.get(rid, {})
