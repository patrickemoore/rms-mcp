"""No tool may return planted personal data, whatever RMS sends back.

Every fake reservation, account and lookup carries values marked with ``PII_MARKER`` (notes, card
and pre-auth data, custom fields, emails, phones, addresses, dates of birth, ID numbers, and fields
RMS does not document). Guest names carry ``NAME_MARKER`` and may appear only when the operator
switches them on. Each tool is called with arguments chosen from its own schema.
"""

import re
from typing import Any

import pytest
from mcp import Client

from tests.fake_rms import NAME_MARKER, PII_MARKER
from tests.fake_rms.pii import UNDOCUMENTED
from tests.privacy.args import RESERVATIONS, arguments_for
from tests.privacy.harness import Output, leak_client, raw_call

pytestmark = pytest.mark.anyio
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")
SEARCH_QUERIES = (str(RESERVATIONS[0]), "Example")


async def outputs(client: Client) -> dict[str, Output]:
    """Call every listed tool once; ``fetch`` gets an id from ``search``."""
    tools = {t.name: t for t in (await client.list_tools()).tools}
    found = {
        n: await raw_call(client, n, arguments_for(t.input_schema))
        for n, t in tools.items()
        if n != "fetch"
    }
    if "fetch" in tools:
        found["fetch"] = await raw_call(client, "fetch", {"id": await _search_id(client)})
    return found


async def _search_id(client: Client) -> str:
    for query in SEARCH_QUERIES:
        payload = (await raw_call(client, "search", {"query": query})).payload
        hits: list[dict[str, Any]] = next(
            (p["results"] for p in payload if isinstance(p, dict) and p.get("results")), []
        )
        if hits:
            return str(hits[0]["id"])
    pytest.fail("search found nothing to fetch")


def _check(tool: str, out: Output, *, names_allowed: bool) -> None:
    assert not out.is_error, f"{tool} failed against the fake: {out.text[:500]}"
    assert PII_MARKER not in out.text, f"{tool} leaked personal data"
    assert not EMAIL.search(out.text), f"{tool} returned something shaped like an email"
    assert not CARD.search(out.text), f"{tool} returned something shaped like a card number"
    assert not set(UNDOCUMENTED) & out.keys, f"{tool} passed through fields RMS does not document"
    assert names_allowed or NAME_MARKER not in out.text, (
        f"{tool} returned guest names while they are off"
    )


@pytest.mark.parametrize("guest_names", [False, True])
async def test_no_tool_returns_planted_personal_data(*, guest_names: bool) -> None:
    async with leak_client(guest_names=guest_names) as (client, fake):
        found = await outputs(client)
    assert found, "the server lists no tools"
    for tool, out in found.items():
        _check(tool, out, names_allowed=guest_names)
    assert fake.writes == []


async def test_guest_names_appear_only_when_switched_on() -> None:
    async with leak_client(guest_names=True) as (client, _):
        found = await outputs(client)
    assert any(NAME_MARKER in out.text for out in found.values()), (
        "names on, yet no tool showed a name"
    )


async def test_suite_reaches_the_planted_records() -> None:
    async with leak_client() as (client, fake):
        found = await outputs(client)
    for tool in (n for n in found if "reservation" in n):
        assert any(str(r) in found[tool].text for r in RESERVATIONS), (
            f"{tool} returned no planted reservation"
        )
    assert any(r.startswith("POST /reservations/search") for r in fake.requests)
    assert any(r.endswith("/actualAccount") for r in fake.requests)
