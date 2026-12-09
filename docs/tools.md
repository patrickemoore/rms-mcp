# Tools

There are 16 tools. Every one is marked read-only (`readOnlyHint: true`, `destructiveHint: false`)
and returns compact JSON that has already been cut down to the fields listed in
[privacy.md](privacy.md).

Conventions:

- Dates are `YYYY-MM-DD` in the property's local time. There is no hidden "today": the model
  always passes explicit dates.
- `property_ids` is optional. Leave it out to cover every property the credential can see.
- Reservation searches and the room, room type and lookup lists are fetched in full from RMS
  (500 rows a page) up to `RMS_MAX_RECORDS`, so counts and filters are exact. Past the cap the
  tool fails with a message asking the model to narrow the query, rather than returning a silently
  truncated list.
- Errors say what went wrong and what to try next, for example
  `RMS returned 404 (nothing exists at that id)`.

## Reservations

| Tool | Arguments | RMS calls |
| --- | --- | --- |
| `search_reservations` | `dates` (`arrive`, `depart`, `created`, `modified` or `cancelled`), `from_date`, `to_date`, `property_ids`, `statuses`, `offset` (default 0), `limit` (default 200, max 1000) | `POST /reservations/search` |
| `get_reservation` | `reservation_id` | `GET /reservations/{id}` |
| `get_reservation_balance` | `reservation_id` | `GET /reservations/{id}/actualAccount` |

`search_reservations` returns `total`, `offset`, `returned`, `next_offset` (null on the last page)
and `reservations`. `statuses` (for example `["Arrived", "Confirmed"]`) is applied by the server
after fetching, because RMS ignores its own status filter. Case and spaces don't matter, so
`No Show` matches `NoShow`.

## Front desk

| Tool | Arguments | What it returns |
| --- | --- | --- |
| `arrivals` | `day`, `property_ids`, `with_cancelled` (default false) | reservations arriving on `day` |
| `departures` | `day`, `property_ids`, `with_cancelled` (default false) | reservations departing on `day` |
| `in_house` | `day`, `property_ids` | reservations staying the night of `day` |
| `balances_owing` | `reservation_ids` (1 to 50) | each reservation's balances, largest first, plus `total_owing` |

Arrivals and departures leave out cancelled and no-show reservations unless `with_cancelled` is
true. `in_house` combines RMS's in-house search with that day's arrivals and keeps stays where
`arrival <= day < departure`, so it is right whichever way RMS reads the date.

`balances_owing` fetches up to four accounts at a time to stay inside RMS's rate limits. If any
reservation fails, the call fails and names each one. Find ids first with `departures`,
`in_house` or `search_reservations`.

## Figures

| Tool | Arguments | What it returns |
| --- | --- | --- |
| `room_nights` | `from_date`, `to_date`, `property_ids` | room-nights sold for those nights, by property, category and status |

Each stay is clipped to the period: a guest staying 28 March to 3 April counts 4 nights in March
(the nights of the 28th to the 31st). Cancelled, no-show, maintenance and blocking reservations
are left out. Occupancy percentages and revenue are not available: RMS's reporting module has no
reliable room count, and receipts and revenue are not exposed.

## Balances

`get_reservation_balance` and `balances_owing` return the account's currency, deposit, total
rate, tax, discount and each balance (`arBalance`, `accommodationBalance`, and the electricity,
gas, water, phone, internet and extras balances), plus `totalOwing`, the sum of every balance.
Balances are not part of a reservation in RMS, so these are separate calls.

## Properties, rooms and lookups

| Tool | Arguments | RMS call |
| --- | --- | --- |
| `list_properties` | none | `GET /properties` |
| `list_areas` | `property_id` | `GET /areas` |
| `list_categories` | `property_id` | `GET /categories` |
| `list_payment_modes` | none | `GET /paymentModes` |
| `list_market_segments` | none | `GET /marketSegments` |
| `list_booking_sources` | none | `GET /bookingSources` |

RMS calls rooms, sites and units "areas", and their types "categories". Reservations carry ids for
payment mode, booking source and market segment; these tools turn them into names. Payment modes
come back as id, code and description only: RMS's billing details (phone and account numbers) are
dropped.

## search and fetch

ChatGPT connectors and deep-research clients look for a `search` tool that returns
`{"results": [{"id", "title", "url"}]}` and a `fetch` tool that returns one document.

- `search` (`query`) matches property, category and area names, and treats a number as a
  reservation id. Ids look like `property:1`, `area:12` or `reservation:345`.
- `fetch` (`id`) returns that record in the same filtered shape. A reservation includes its
  balances.

The `url` is the record's RMS API address, because RMS's web app has no public record links.

## What there isn't

- **No writes.** The HTTP client refuses anything but `GET` and `POST` to a `/search` path (and
  the sign-in call) before it leaves the server.
- **No raw API access.** There is no tool for arbitrary RMS paths. Such a tool would reach guest
  profiles, receipts and card data and bypass the field filter.
- **No guest profiles, receipts or transactions.** Only reservation, account-balance, property,
  room and lookup data.
