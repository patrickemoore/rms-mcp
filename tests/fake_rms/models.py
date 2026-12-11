"""Cut full records down to RMS's lite and basic model types, as the real API does."""

from typing import Any

from tests.fake_rms.pii import DOCUMENTED

RESERVATION_LITE = (
    "id",
    "accountId",
    "areaId",
    "arrivalDate",
    "cancelledDate",
    "categoryId",
    "departureDate",
    "guestId",
    "rateTypeId",
    "rateTypeName",
    "status",
)
# basic has no names, area or category names, or propertyId; it does carry notes and custom fields.
RESERVATION_BASIC = (
    *RESERVATION_LITE,
    "adults",
    "children",
    "infants",
    "bookingSourceId",
    "groupReservationId",
    "marketSegmentId",
    "subMarketSegmentId",
    *(
        k
        for k in DOCUMENTED
        if k not in {"cardId", "preAuthCode", "preAuthExpDate", "attendees", "billing", "eta"}
    ),
)
AREA_LITE = ("id", "name", "categoryId", "propertyId")
CATEGORY_LITE = ("id", "name", "propertyId")
PROPERTY_LITE = ("id", "name", "inactive")
LITE = {"areas": AREA_LITE, "categories": CATEGORY_LITE, "properties": PROPERTY_LITE}


def _pick(record: dict[str, Any], keys: tuple[str, ...]) -> dict[str, Any]:
    return {k: record[k] for k in keys if k in record}


def reservation(record: dict[str, Any], model: str) -> dict[str, Any]:
    """One reservation in the requested model type (``basic`` when unset, like RMS)."""
    if model == "full":
        return record
    return _pick(record, RESERVATION_LITE if model == "lite" else RESERVATION_BASIC)


def lookup(kind: str, record: dict[str, Any], model: str) -> dict[str, Any]:
    """A property, area or category in the requested model type; basic and full return all of it."""
    return _pick(record, LITE[kind]) if model == "lite" else record
