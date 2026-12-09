"""Walk RMS's ``limit``/``offset`` pages up to a hard cap."""

from collections.abc import Awaitable, Callable, Mapping
from typing import Any

from rms_mcp.rms.client import Params
from rms_mcp.rms.errors import RmsError, TooManyRecordsError

PAGE = 500  # RMS's maximum page size
Page = Callable[[Params], Awaitable[Any]]


async def collect(fetch: Page, params: Params, cap: int) -> list[dict[str, Any]]:
    """Call ``fetch`` page by page; raise if more than ``cap`` records exist."""
    rows: list[dict[str, Any]] = []
    while True:
        page = await fetch({**params, "limit": PAGE, "offset": len(rows)})
        if not isinstance(page, list):
            raise RmsError(0, "RMS returned something other than a list where a list was expected")
        rows.extend(dict(r) for r in page if isinstance(r, Mapping))
        if len(rows) > cap:
            raise TooManyRecordsError(cap)
        if len(page) < PAGE:
            return rows
