"""The model cannot ask for more fields: no tool argument widens the output."""

import re

import pytest

from tests.privacy.harness import leak_client

pytestmark = pytest.mark.anyio
WIDENING = re.compile(
    r"field|include|pii|guest_?name|raw|verbose|model_?type|full|detail|path|endpoint",
    re.IGNORECASE,
)


async def test_no_argument_can_widen_output() -> None:
    async with leak_client() as (client, _):
        tools = (await client.list_tools()).tools
    for tool in tools:
        names = list(tool.input_schema.get("properties", {}))
        assert not [n for n in names if WIDENING.search(n)], (
            f"{tool.name} takes a field-widening argument"
        )


async def test_every_tool_is_read_only() -> None:
    async with leak_client() as (client, _):
        tools = (await client.list_tools()).tools
    for tool in tools:
        assert tool.annotations is not None, tool.name
        assert tool.annotations.read_only_hint is True, tool.name
        assert tool.annotations.destructive_hint is False, tool.name
