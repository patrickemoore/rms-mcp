# Changelog

## 0.1.0

First release.

- 16 read-only tools for RMS Cloud: reservation search with a working status filter, arrivals,
  departures, in house, room-nights, balances owing, properties, rooms, room types and lookup
  tables, plus `search` and `fetch` for ChatGPT.
- Guest contact details never leave the server; guest names only when the operator turns them on.
- Remote mode for claude.ai and ChatGPT behind your own OpenID Connect sign-in, with an email
  allowlist and an audit line per tool call.
- Claude Desktop extension, PyPI package, container image and a Cloud Run setup with a hard
  spending cap.
