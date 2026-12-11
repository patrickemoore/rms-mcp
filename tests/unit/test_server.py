"""Server wiring: every tool is annotated read-only, and instructions are sent."""

import re
from pathlib import Path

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


async def test_readme_tool_table_matches_the_server(mcp_client: Client) -> None:
    readme = (Path(__file__).parents[2] / "README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| `(\w+)` \| .+ \| (yes|no) \|$", readme, re.MULTILINE)
    tools = (await mcp_client.list_tools()).tools
    hints = {
        t.name: "yes" if t.annotations and t.annotations.read_only_hint else "no" for t in tools
    }
    assert dict(rows) == hints
    assert len(rows) == len(hints)
