"""Call every tool once against a real RMS account and print a pass/fail table.

Usage: set RMS_CLIENT_ID, RMS_CLIENT_PASSWORD, RMS_AGENT_ID and RMS_AGENT_PASSWORD
(see docs/setup.md),
then run ``uv run python scripts/verify_live.py``.

Read-only, like the server. The table shows only the status, the shape of each answer and a
privacy scan, never the records, so it is safe to paste into docs/verification.md.
RMS_VERIFY_DAY=YYYY-MM-DD picks the day to check around (default: today).
"""

import asyncio
import json
import logging
import os
import sys
from datetime import date
from typing import Any

from mcp import Client

from live_checks import checks, follow_ups, privacy
from rms_mcp.config import load_settings
from rms_mcp.rms import RmsClient
from rms_mcp.server import build_server

Row = tuple[str, bool, str, str]


def shape(value: Any) -> str:  # noqa: ANN401 - any JSON
    """Describe an answer without showing its contents."""
    if isinstance(value, list):
        return f"list of {len(value)}"
    if isinstance(value, dict):
        keys = sorted(value)
        return "object: " + ", ".join(keys[:6]) + (", ..." if len(keys) > 6 else "")  # noqa: PLR2004
    return type(value).__name__


async def run(client: Client, tool: str, args: dict[str, Any]) -> tuple[Row, Any]:
    """Call one tool; return its table row and decoded answer."""
    result = await client.call_tool(tool, args)
    text = getattr(result.content[0], "text", "") if result.content else ""
    if result.is_error:
        return (tool, False, text[:160], "-"), None
    answer = (
        result.structured_content if result.structured_content is not None else json.loads(text)
    )
    return (tool, True, shape(answer), privacy(json.dumps(answer))), answer


def first_property(answer: Any) -> int:  # noqa: ANN401 - any JSON
    """Return the first active property's id."""
    rows = answer if isinstance(answer, list) else answer.get("properties", [])
    return int(next(r for r in rows if not r.get("inactive"))["id"])


async def verify(day: date) -> list[Row]:
    """Run every check and return the table rows."""
    settings = load_settings()
    async with Client(build_server(lambda: RmsClient(settings))) as client:
        row, props = await run(client, "list_properties", {})
        if not row[1]:
            return [row]
        rows, found = [row], {}
        for tool, args in checks(day, first_property(props)):
            row, found[tool] = await run(client, tool, args)
            rows.append(row)
        ids = [r["id"] for r in (found.get("search_reservations") or {}).get("reservations", [])]
        rows += [(await run(client, tool, args))[0] for tool, args in follow_ups(ids)]
    return rows


def main() -> int:
    """Print the table; exit 1 if any tool failed or the privacy scan flagged anything."""
    logging.disable(logging.INFO)  # keep request URLs out of the output
    day = date.fromisoformat(os.environ.get("RMS_VERIFY_DAY") or date.today().isoformat())  # noqa: DTZ011
    rows = asyncio.run(verify(day))
    print("| Tool | Result | Answer | Privacy |\n| --- | --- | --- | --- |")
    for tool, passed, detail, scan in rows:
        print(
            f"| `{tool}` | {'pass' if passed else 'FAIL'} | {detail.replace('|', '/')} | {scan} |"
        )
    return int(any(not passed or scan.startswith("LEAK") for _, passed, _, scan in rows))


if __name__ == "__main__":
    sys.exit(main())
