"""POST /reservations/search filtering, including the real API's quirks.

Quirks copied on purpose: an empty body is a 400, and ``listOfStatus`` (and the older
``reservationStatuses``) is accepted but ignored, so callers must filter on ``status`` themselves.
``cancelledFrom/To`` and ``inhouseOnDate`` are not in the spec but work on the live API.
"""

from typing import Any

IGNORED = frozenset({"listOfStatus", "reservationStatuses"})
WINDOWS = {
    "arrive": "arrivalDate",
    "depart": "departureDate",
    "created": "createdDate",
    "modified": "modifiedDate",
    "cancelled": "cancelledDate",
}
ID_LISTS = {
    "propertyIds": "propertyId",
    "reservationIds": "id",
    "areaIds": "areaId",
    "categoryIds": "categoryId",
    "guestIds": "guestId",
    "accountIds": "accountId",
    "groupReservationIds": "groupReservationId",
}


def _stamp(value: str) -> str:
    """RMS accepts ``YYYY-MM-DDTHH:MM:SS`` in requests and answers ``YYYY-MM-DD HH:MM:SS``."""
    return value.replace("T", " ")


def has_filter(body: dict[str, Any]) -> bool:
    """True when the body holds at least one non-empty value, which RMS requires."""
    return any(v not in (None, "", [], {}) for v in body.values())


Check = tuple[str, str, Any]


def _checks(body: dict[str, Any]) -> list[Check]:
    checks: list[Check] = [
        ("in", field, set(body[key])) for key, field in ID_LISTS.items() if body.get(key)
    ]
    for prefix, field in WINDOWS.items():
        if start := body.get(f"{prefix}From"):
            checks.append((">=", field, _stamp(start)))
        if end := body.get(f"{prefix}To"):
            checks.append(("<=", field, _stamp(end)))
    if day := body.get("inhouseOnDate"):
        checks.append(("inhouse", "", str(day)[:10]))
    return checks


def _passes(row: dict[str, Any], check: Check) -> bool:
    kind, field, value = check
    if kind == "inhouse":
        return bool(row["arrivalDate"][:10] <= value < row["departureDate"][:10])
    if kind == "in":
        return row[field] in value
    return bool(row[field] >= value) if kind == ">=" else bool(row[field] <= value)


def matching(rows: list[dict[str, Any]], body: dict[str, Any]) -> list[dict[str, Any]]:
    """Every row that passes every filter in ``body`` (status filters are ignored, as live)."""
    checks = _checks({k: v for k, v in body.items() if k not in IGNORED})
    return [row for row in rows if all(_passes(row, check) for check in checks)]
