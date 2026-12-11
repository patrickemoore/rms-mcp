"""Allowlisted output shapes. Nothing RMS sends reaches the model unless it is named here.

RMS records carry guest contact details, card tokens, notes and free-text custom fields. Each
tool maps records through one of the views below, so new or unknown RMS fields never pass
through. Guest names are the only optional personal field, and only the operator can turn them
on (``RMS_SHOW_GUEST_NAME``); no tool argument can.
"""

from collections.abc import Iterable, Mapping
from typing import Any

Record = Mapping[str, Any]

RESERVATION = (
    "id", "propertyId", "status", "reservationType", "arrivalDate", "departureDate", "createdDate",
    "cancelledDate", "areaId", "areaName", "categoryId", "categoryName", "rateTypeId",
    "rateTypeName", "paymentModeId", "bookingSourceId", "bookingSourceName", "marketSegmentId",
    "subMarketSegmentId", "groupReservationId", "accountId", "adults", "children", "infants",
    "longTerm",
)  # fmt: skip
GUEST_NAME = ("guestGiven", "guestSurname")
BALANCES = (
    "arBalance", "accommodationBalance", "electricityBalance", "gasBalance", "waterBalance",
    "phoneBalance", "internetBalance", "extrasBalance",
)  # fmt: skip
ACCOUNT = (
    "reservationId",
    "accountId",
    "currencyCode",
    "deposit",
    "totalRate",
    "tax",
    "discountAmount",
    *BALANCES,
)
PROPERTY = ("id", "name", "code", "inactive", "timeZone", "timeZoneId", "accountingDate")
AREA = (
    "id",
    "name",
    "propertyId",
    "categoryId",
    "inactive",
    "cleanStatus",
    "maxOccupants",
    "interconnecting",
)
CATEGORY = (
    "id", "name", "code", "propertyId", "inactive", "categoryClass", "numberOfAreas",
    "maxOccupantsPerCategory", "numberOfBedrooms",
)  # fmt: skip
PAYMENT_MODE = ("id", "code", "description", "inactive")
LOOKUP = ("id", "name", "code", "inactive", "groupingId")
NO_DATE = ("1900-01-01", "0001-01-01")  # RMS placeholders for "never", e.g. a cancelledDate
DATE_FIELDS = frozenset(
    {"arrivalDate", "departureDate", "createdDate", "cancelledDate", "accountingDate"}
)


def pick(record: Record, fields: Iterable[str]) -> dict[str, Any]:
    """Keep only ``fields`` that are present and not null; dates become YYYY-MM-DD."""
    out: dict[str, Any] = {}
    for key in fields:
        value = record.get(key)
        if value is None or value == "" or (key in DATE_FIELDS and str(value).startswith(NO_DATE)):
            continue
        out[key] = day(value) if key in DATE_FIELDS else value
    return out


def day(value: object) -> object:
    """``2026-03-01T14:00:00`` becomes ``2026-03-01``; anything else is left alone."""
    return value[:10] if isinstance(value, str) and len(value) >= 10 and value[4] == "-" else value  # noqa: PLR2004


def reservation_view(record: Record, *, guest_names: bool) -> dict[str, Any]:
    """Map to the compact reservation shape: ids, dates, status, room, rate and source."""
    return pick(record, RESERVATION + (GUEST_NAME if guest_names else ()))


def account_view(record: Record) -> dict[str, Any]:
    """Balances and totals only; adds ``totalOwing``, the sum of every balance."""
    view = pick(record, ACCOUNT)
    view["totalOwing"] = round(sum(float(record.get(k) or 0) for k in BALANCES), 2)
    return view


def many(records: object, fields: Iterable[str]) -> list[dict[str, Any]]:
    """Apply ``pick`` to each mapping in a list (anything else becomes an empty list)."""
    keep = tuple(fields)
    rows = records if isinstance(records, list) else []
    return [pick(r, keep) for r in rows if isinstance(r, Mapping)]
