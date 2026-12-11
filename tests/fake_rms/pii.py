"""Invented personal data planted in fake records so leak tests can look for it.

Every value that must never reach a tool result contains ``PII_MARKER``. Guest names contain
``NAME_MARKER`` instead, because an operator may switch names on. Leak tests serialise a tool
result and assert neither marker appears (``NAME_MARKER`` only while names are off).
"""

from typing import Any

PII_MARKER = "zqpii"
NAME_MARKER = "zqname"


def _p(label: str) -> str:
    return f"{PII_MARKER}-{label}"


def guest_name(n: int) -> dict[str, str]:
    """A made-up given name and surname that carry the name marker."""
    return {"guestGiven": f"{NAME_MARKER}given{n}", "guestSurname": f"{NAME_MARKER}surname{n}"}


# Free-text, card and custom fields that RMS documents on reservations (basic and full models).
DOCUMENTED: dict[str, Any] = {
    "notes": _p("note: guest allergic to nuts, call 0400 000 000"),
    "otaNotes": _p("ota note"),
    "housekeepingNote": _p("housekeeping note"),
    "cardId": _p("card-4111111111111111"),
    "preAuthCode": _p("preauth"),
    "preAuthExpDate": _p("2029-12-31"),
    "attendees": _p("attendees"),
    "billing": _p("billing address 1 Example Street"),
    "eta": _p("eta"),
    "eventName": _p("event"),
    "externalReservationId": _p("external-id"),
    "voucherId": _p("voucher"),
    "otaRef1": _p("ota-ref-1"),
    "otaRef2": _p("ota-ref-2"),
    "otaRef3": _p("ota-ref-3"),
    **{f"userDefined{i}": _p(f"custom-{i}") for i in range(1, 11)},
}

# Fields RMS does not document on reservations but could add or embed; an allowlist must drop them.
UNDOCUMENTED: dict[str, Any] = {
    "guestEmail": _p("guest@example.invalid"),
    "guestMobile": _p("+61 400 000 000"),
    "guestPhone": _p("+61 2 0000 0000"),
    "guestAddress": _p("1 Example Street, Exampletown"),
    "guestDateOfBirth": _p("1980-01-01"),
    "passportId": _p("passport-PA0000000"),
    "driversLicence": _p("licence-000000"),
    "creditCardNumber": _p("4111 1111 1111 1111"),
    "guest": {"email": _p("nested@example.invalid"), "idNumber": _p("id-0000")},
}

# Account fields that describe people or transactions rather than balances.
ACCOUNT: dict[str, Any] = {
    "discountReason": _p("discount reason"),
    "upgradeReason": _p("upgrade reason"),
    "taxExemption": _p("tax exemption number"),
    "transactions": [
        {"description": _p("room service"), "cardReference": _p("card-ref"), "amount": 12.5}
    ],
}

# Lookup fields that could carry contact details.
LOOKUP: dict[str, Any] = {
    "contactEmail": _p("ops@example.invalid"),
    "contactPhone": _p("+61 3 0000 0000"),
}
