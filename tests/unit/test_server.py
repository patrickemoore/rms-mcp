"""Server wiring: every tool is annotated read-only, and instructions are sent."""

import pytest
from mcp import Client

pytestmark = pytest.mark.anyio


async def test_all_tools_are_read_only(mcp_client: Client) -> None:
    for tool in (await mcp_client.list_tools()).tools:
        assert tool.annotations is not None
        assert tool.annotations.read_only_hint is True
        assert tool.annotations.destructive_hint is False
        assert tool.description


async def test_instructions_are_sent(mcp_client: Client) -> None:
    assert "YYYY-MM-DD" in (mcp_client.instructions or "")
