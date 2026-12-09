"""Paging stops on a short page and refuses to pass the cap."""

from typing import Any

import pytest

from rms_mcp.rms import RmsError, TooManyRecordsError
from rms_mcp.rms.client import Params
from rms_mcp.rms.paging import PAGE, collect

pytestmark = pytest.mark.anyio


def pages(total: int) -> Any:
    seen: list[Params] = []

    async def fetch(params: Params) -> list[dict[str, int]]:
        seen.append(params)
        start = int(params["offset"] or 0)
        return [{"id": i} for i in range(start, min(total, start + PAGE))]

    return fetch, seen


async def test_walks_pages_until_short() -> None:
    fetch, seen = pages(PAGE + 3)
    rows = await collect(fetch, {"modelType": "full"}, 5000)
    assert len(rows) == PAGE + 3
    assert [p["offset"] for p in seen] == [0, PAGE]
    assert seen[0] == {"modelType": "full", "limit": PAGE, "offset": 0}


async def test_cap() -> None:
    fetch, _ = pages(PAGE * 3)
    with pytest.raises(TooManyRecordsError, match=r"More than 600 records.*Narrow"):
        await collect(fetch, {}, 600)


async def test_non_list_is_an_error() -> None:
    async def fetch(_: Params) -> dict[str, int]:
        return {"id": 1}

    with pytest.raises(RmsError, match="other than a list"):
        await collect(fetch, {}, 10)
