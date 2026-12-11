"""Run the real server, its real RMS client and the fake RMS together, in-process."""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any

import httpx2
from mcp import Client

from rms_mcp.config import Settings
from rms_mcp.rms import RmsClient
from rms_mcp.server import build_server
from tests.fake_rms import (
    AGENT_ID,
    AGENT_PASSWORD,
    CLIENT_ID,
    CLIENT_PASSWORD,
    FakeState,
    create_app,
)


@dataclass
class Output:
    """One tool result: whether it failed, the decoded payload, its text and every key in it."""

    is_error: bool
    payload: Any
    text: str
    keys: set[str]


@asynccontextmanager
async def leak_client(*, guest_names: bool = False) -> AsyncIterator[tuple[Client, FakeState]]:
    """An MCP client on the server, wired to a fresh fake; also yields the fake's state."""
    app = create_app()
    settings = Settings(
        client_id=CLIENT_ID,
        client_password=CLIENT_PASSWORD,
        agent_id=AGENT_ID,
        agent_password=AGENT_PASSWORD,
        base_url="https://restapi.test",
        guest_names=guest_names,
    )
    server = build_server(lambda: RmsClient(settings, transport=httpx2.ASGITransport(app=app)))
    async with Client(server) as client:
        yield client, app.state.fake


def _decode(value: Any) -> Any:
    """Decode JSON wherever it hides, including JSON text inside string fields."""
    if isinstance(value, str) and value[:1] in "[{":
        try:
            return _decode(json.loads(value))
        except ValueError:
            return value
    if isinstance(value, dict):
        return {k: _decode(v) for k, v in value.items()}
    return [_decode(v) for v in value] if isinstance(value, list) else value


def _keys(value: Any) -> set[str]:
    if isinstance(value, dict):
        return set(value).union(*(_keys(v) for v in value.values()))
    return set().union(*(_keys(v) for v in value)) if isinstance(value, list) else set()


async def raw_call(client: Client, tool: str, args: dict[str, Any]) -> Output:
    """Call a tool and capture everything it sent back."""
    result = await client.call_tool(tool, args)
    texts = [getattr(c, "text", "") for c in result.content]
    payload = _decode([result.structured_content, *texts])
    return Output(bool(result.is_error), payload, json.dumps(payload, default=str), _keys(payload))
