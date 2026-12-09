# rms-mcp

<!-- mcp-name: io.github.patrickemoore/rms-mcp -->

An [MCP](https://modelcontextprotocol.io) server that lets Claude, ChatGPT or any MCP client read
data from [RMS Cloud](https://www.rmscloud.com), the hotel and accommodation property management
system: reservations, arrivals and departures, who is in house, room-nights, rooms and balances owing.

It only reads. It sends `GET` requests and `POST` requests to RMS search endpoints, nothing else,
so it cannot change a booking. Guest contact details never leave the server: every record is cut
down to an explicit list of fields before the model sees it.

> **Status: 0.1.0, not yet released.** Every tool is tested against a fake RMS API built from RMS's
> published spec, but nothing has been run against a real RMS account yet.

<p align="center"><img src="docs/architecture.svg" alt="An MCP client talks to rms-mcp over stdio or HTTPS. rms-mcp holds one RMS credential and sends only GET and search requests to the RMS REST API. In remote mode it signs people in through your own sign-in provider." width="760"></p>

## What you can ask

- "Who's arriving at the beach property tomorrow, and which rooms are they in?"
- "How many room-nights did we sell in March, by room type?"
- "Which guests leaving on Friday still owe money?"
- "How many bookings came from each booking source last month?"

There are 16 read-only tools: reservation search with a status filter that works, arrivals,
departures, in house, room-nights, balances, properties, rooms, room types and the lookup tables,
plus `search`/`fetch` for ChatGPT. Details in [docs/tools.md](docs/tools.md).

## Setup

**1. Get RMS API credentials.** RMS has no personal API tokens. Your organisation needs REST API
access from RMS: a client id and password, plus an agent id and password for the integration.
Ask for the read-only reporting module (`Datawarehouse`). Note which region your account is on
(`au`, `us`, `eu` or `cn`).

**2. Add it to Claude.**

Claude Desktop: download
[rms-mcp.mcpb](https://github.com/patrickemoore/rms-mcp/releases/latest/download/rms-mcp.mcpb),
open it, click **Install** and fill in the four credentials. Nothing else to install.

Claude Code (needs [uv](https://docs.astral.sh/uv/getting-started/installation/)):

```sh
claude mcp add rms -e RMS_CLIENT_ID=1234 -e RMS_CLIENT_PASSWORD=... \
  -e RMS_AGENT_ID=5678 -e RMS_AGENT_PASSWORD=... -e RMS_REGION=au -- uvx rms-mcp
```

Other MCP clients and every setting: [docs/setup.md](docs/setup.md).

For claude.ai or ChatGPT, or to share one server with your team, run it as a remote connector
behind your own sign-in (Google Workspace, Microsoft Entra, Cognito, Okta and others):
[docs/remote.md](docs/remote.md). [docs/deploy.md](docs/deploy.md) sets that up on Google Cloud
Run with a hard spending cap.

## Check it works

Ask Claude: **"Use RMS to list my properties."** It should call `list_properties` and name them.
A wrong credential gives `RMS returned 401 (the RMS credential or token was refused)`.

Without an AI client, the MCP Inspector lets you call the tools by hand:

```sh
npx @modelcontextprotocol/inspector -e RMS_CLIENT_ID=1234 -e RMS_CLIENT_PASSWORD=... \
  -e RMS_AGENT_ID=5678 -e RMS_AGENT_PASSWORD=... uvx rms-mcp
```

## Privacy and security

- Reservations come back as ids, dates, status, room, room type, rate, payment mode, source and
  segment. Guest email, phone, address, date of birth, ID documents, cards, notes and custom fields
  are never returned. Guest names are off unless the operator turns them on.
- Only the operator's settings decide what comes out. No tool argument can widen it.
- One RMS credential serves everyone who can use the server, so everyone sees the same data. In
  remote mode an email allowlist decides who gets in, and every tool call is logged with who made it.
- Nothing is stored except the RMS auth token, held in memory. Results are never cached.
- `--http` mode has no sign-in of its own: keep it on localhost.

More in [docs/privacy.md](docs/privacy.md).

## Docs

[Setup](docs/setup.md) · [Tools](docs/tools.md) · [Privacy](docs/privacy.md) ·
[Remote mode](docs/remote.md) · [Cloud Run deployment](docs/deploy.md) · [Cost](docs/cost.md) ·
[Design decisions](docs/decisions.md) · [Development](docs/development.md)

## Development

```sh
uv sync
uv run pytest --cov      # unit and end-to-end tests, 90% branch coverage gate
```

CI runs strict lint, types, size limits, dead-code and dependency checks, and the tests on Linux,
macOS and Windows. See [docs/development.md](docs/development.md).

## Disclaimer

rms-mcp is an independent project, not affiliated with or endorsed by RMS Cloud. It is provided
"as is" under the Apache-2.0 licence, without warranty. You are responsible for using it in line
with RMS's terms and the privacy laws that apply to your guests' data. See
[docs/disclaimer.md](docs/disclaimer.md).
