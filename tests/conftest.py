"""Shared fixtures: an MCP client wired to the server, wired to a stand-in for RMS."""

import json
from collections.abc import AsyncIterator
from dataclasses import replace
from typing import Any

import pytest
from mcp import Client

from rms_mcp.config import Settings
from rms_mcp.rms import RmsClient
from rms_mcp.server import build_server
from tests.unit.stub import BASE, transport


@pytest.fixture
def anyio_backend() -> str:
    """Run async tests on asyncio only."""
    return "asyncio"


def make_settings(**overrides: Any) -> Settings:
    """Settings pointing at the stub, with test credentials."""
    return replace(
        Settings(client_id=1, client_password="cp", agent_id=2, agent_password="ap"), **overrides
    )


def make_rms(**overrides: Any) -> RmsClient:
    """A real RmsClient whose HTTP goes to the stub."""
    return RmsClient(make_settings(base_url=BASE, **overrides), transport=transport())


@pytest.fixture
async def mcp_client() -> AsyncIterator[Client]:
    """An in-process MCP client connected to the server."""
    async with Client(build_server(make_rms)) as client:
        yield client


async def call(client: Client, tool: str, args: dict[str, Any] | None = None) -> Any:
    """Call a tool and return its decoded JSON (or the error text)."""
    result = await client.call_tool(tool, args or {})
    if result.structured_content is not None:
        return result.structured_content
    text = result.content[0].text  # type: ignore[union-attr]
    return text if result.is_error else json.loads(text)
