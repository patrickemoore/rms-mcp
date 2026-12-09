# rms-mcp

<!-- mcp-name: io.github.patrickemoore/rms-mcp -->

An [MCP](https://modelcontextprotocol.io) server that lets Claude (or any MCP client) read data
from [RMS Cloud](https://www.rmscloud.com), the hotel and accommodation property management
system: reservations, arrivals and departures, rooms, room types and balances owing.

It is read-only by construction: it only sends `GET` requests and `POST` requests to RMS search
endpoints, so it cannot change anything in RMS. Guest personal data is filtered out on the server
before anything reaches the model.

> **Status: under construction.** The repository, CI and release pipeline are in place; the RMS
> client and tools are being built. Nothing has been run against a real RMS account yet.

## Development

Needs [uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
uv sync
uv run pytest --cov      # unit and end-to-end tests, 90% branch coverage gate
uv run ruff check . && uv run ruff format --check . && uv run mypy
```

CI runs every check on Linux, macOS and Windows; see [docs/development.md](docs/development.md).

## Disclaimer

rms-mcp is an independent project, not affiliated with or endorsed by RMS Cloud. It is provided
"as is" under the Apache-2.0 licence, without warranty. You are responsible for using it in line
with RMS's terms and the privacy laws that apply to your guests' data. See
[docs/disclaimer.md](docs/disclaimer.md).
