"""Shared fixtures."""

from collections.abc import AsyncIterator

import pytest
from mcp import Client

from rms_mcp.server import build_server


@pytest.fixture
def anyio_backend() -> str:
    """Run async tests on asyncio only."""
    return "asyncio"


@pytest.fixture
async def mcp_client() -> AsyncIterator[Client]:
    """An in-process MCP client connected to the server."""
    async with Client(build_server()) as client:
        yield client
