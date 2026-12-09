# Privacy and security

Guest data is as sensitive as staff HR data, and RMS records carry plenty of it: contact details,
dates of birth, ID and passport numbers, card tokens, notes and free-text custom fields. rms-mcp is
built so none of that reaches the model.

## The rules

1. **Allowlist, never blocklist.** Every tool maps RMS records to an explicit list of fields in
   [`src/rms_mcp/privacy.py`](../src/rms_mcp/privacy.py). A field RMS adds tomorrow is dropped
   until someone adds it to that list on purpose.
2. **Guest names are the only optional personal field,** and they are off by default.
3. **Only the operator decides.** Guest names are switched on with `RMS_SHOW_GUEST_NAME` in the
   server's environment. No tool argument can widen the output, so a model (or a prompt hidden in
   RMS data) cannot ask for more.
4. **Nothing is stored** except the RMS auth token, which lives in memory until it expires.
   Results are never cached or written to disk.
5. **No raw API access.** There are no tools for arbitrary RMS paths, which would reach guest
   profiles, receipts and card data.

## What each tool can return

| Record | Fields |
| --- | --- |
| Reservation | `id`, `propertyId`, `status`, `reservationType`, `arrivalDate`, `departureDate`, `createdDate`, `cancelledDate`, `areaId`, `areaName`, `categoryId`, `categoryName`, `rateTypeId`, `rateTypeName`, `paymentModeId`, `bookingSourceId`, `bookingSourceName`, `marketSegmentId`, `subMarketSegmentId`, `groupReservationId`, `accountId`, `adults`, `children`, `infants`, `longTerm`; plus `guestGiven` and `guestSurname` only with `RMS_SHOW_GUEST_NAME=true` |
| Account (balances) | `reservationId`, `accountId`, `currencyCode`, `deposit`, `totalRate`, `tax`, `discountAmount`, the eight balances, and the computed `totalOwing` |
| Property | `id`, `name`, `code`, `inactive`, `timeZone`, `timeZoneId`, `accountingDate` |
| Area (room) | `id`, `name`, `propertyId`, `categoryId`, `inactive`, `cleanStatus`, `maxOccupants`, `interconnecting` |
| Category (room type) | `id`, `name`, `code`, `propertyId`, `inactive`, `categoryClass`, `numberOfAreas`, `maxOccupantsPerCategory`, `numberOfBedrooms` |
| Payment mode | `id`, `code`, `description`, `inactive` |
| Market segment, booking source | `id`, `name`, `code`, `inactive`, `groupingId` |

Never returned, whatever the settings: guest email, phone, address, date of birth, ID and
passport numbers, card details, notes, custom fields, account transactions and their
descriptions, and payment-mode billing details. Room-nights and the front-desk counts are
computed from the fields above.

The test suite checks this with a fake RMS whose records are full of made-up personal data in
every field RMS documents, and asserts that none of it appears in any tool's output.

## One credential, shared

RMS has no per-user permissions on its API. Everyone who can use a given rms-mcp server sees
everything its RMS agent can see. That makes two things matter more than usual:

- **Who can connect.** Locally, that's whoever can use your computer. In remote mode it is the
  email allowlist behind your own sign-in provider ([remote.md](remote.md)).
- **The audit log.** In remote mode each tool call writes one JSON line with the signed-in user,
  the tool and its arguments, never the results. It is the only way to answer "who looked at
  what".

## What it protects against

- **Accidental writes.** The HTTP client checks every request before it is sent: `GET`, `POST` to a
  path ending in `/search`, or the `POST /authToken` sign-in. Anything else, and any path with a
  `..` segment, is refused.
- **Credentials in logs.** Passwords are never printed; the settings object hides them. Errors
  quote RMS's status and message, never the request.
- **Plain-text transport.** A non-HTTPS `RMS_BASE_URL` is refused (localhost is allowed for tests).

## What it does not protect against

- **What the model provider sees.** Data a tool returns goes to your MCP client's model provider
  under their terms. With guest names on, that includes names.
- **Prompt injection from RMS data.** Names and lookup descriptions reach the model as text. The
  server is read-only, so the worst outcome is a misleading answer, not a changed booking.
- **An open HTTP port.** `--http` has no sign-in. It binds to `127.0.0.1` by default and warns if
  you bind anywhere else.

## Your obligations

If you run rms-mcp, you are the operator for your guests' data under the privacy laws that apply
to you (for example the Australian Privacy Principles or the GDPR). Keep guest names off unless you
need them, limit who can connect, and keep the audit log. See [disclaimer.md](disclaimer.md).

Report vulnerabilities privately through
[GitHub security advisories](https://github.com/patrickemoore/rms-mcp/security/advisories/new).
