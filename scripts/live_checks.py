"""The calls ``verify_live.py`` makes: one per tool, with arguments any account accepts."""

import re
from datetime import date, timedelta
from typing import Any

Check = tuple[str, dict[str, Any]]
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")
STATIC: list[Check] = [
    ("list_payment_modes", {}),
    ("list_market_segments", {}),
    ("list_booking_sources", {}),
]


def checks(day: date, property_id: int) -> list[Check]:
    """One call per list or report tool for one property, around ``day``."""
    ids = {"property_ids": [property_id]}
    fortnight = {
        "from_date": (day - timedelta(14)).isoformat(),
        "to_date": (day + timedelta(14)).isoformat(),
    }
    return [
        *STATIC,
        ("list_areas", {"property_id": property_id}),
        ("list_categories", {"property_id": property_id}),
        ("search_reservations", {"dates": "arrive", **fortnight, **ids, "limit": 20}),
        ("arrivals", {"day": day.isoformat(), **ids}),
        ("departures", {"day": day.isoformat(), **ids}),
        ("in_house", {"day": day.isoformat(), **ids}),
        (
            "room_nights",
            {"from_date": (day - timedelta(7)).isoformat(), "to_date": day.isoformat(), **ids},
        ),
    ]


def follow_ups(reservation_ids: list[int]) -> list[Check]:
    """Single-reservation tools, on reservations the search found."""
    if not reservation_ids:
        return []
    first = reservation_ids[0]
    return [
        ("get_reservation", {"reservation_id": first}),
        ("get_reservation_balance", {"reservation_id": first}),
        ("balances_owing", {"reservation_ids": reservation_ids[:5]}),
        ("search", {"query": str(first)}),
        ("fetch", {"id": f"reservation:{first}"}),
    ]


def privacy(text: str) -> str:
    """Flag anything shaped like an email or card number, without showing it."""
    found = [
        name for name, pattern in (("email", EMAIL), ("card number", CARD)) if pattern.search(text)
    ]
    return "LEAK: " + ", ".join(found) if found else "clean"
