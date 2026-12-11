"""Draw docs/hero.png from a real tool call against the fake RMS (see docs/hero.md)."""

import html
import json
import tempfile
from pathlib import Path
from typing import Any

import anyio
from mcp import Client

from screenshot import screenshot
from tests.e2e.helpers import fake_rms, stdio_params

HERE = Path(__file__).parent
TOOL, ARGS = "balances_owing", {"reservation_ids": [1001, 1002, 1006]}
KEEP = ("reservationId", "totalOwing")
PAGE = """<!doctype html><html><head><style>
body {margin: 0; width: 1280px; height: 640px; background: #EEF2F7; display: flex;
  align-items: center; gap: 48px; padding: 0 56px; box-sizing: border-box;
  font-family: Inter, "Segoe UI", Helvetica, Arial, sans-serif; color: #1B1F2A}
.words {flex: 0 0 440px} h1 {font-size: 72px; margin: 0 0 20px}
.tag {font-size: 40px; line-height: 1.25; font-weight: 600}
.note {font-size: 20px; color: #64748B; margin-top: 24px}
.window {flex: 1; min-width: 0; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px}
.bar {height: 36px; border-bottom: 1px solid #E2E8F0; padding-left: 16px; display: flex; gap: 8px;
  align-items: center} .bar i {width: 12px; height: 12px; border-radius: 6px; background: #CBD5E1}
pre {margin: 0; padding: 20px 24px; font: 19px/1.5 "JetBrains Mono", Consolas, monospace}
.call {color: #2563EB; font-weight: 600}
</style></head><body><div class="words"><h1>RMS MCP</h1>
<div class="tag">Ask your AI assistant about your RMS bookings.</div>
<div class="note">Read-only MCP server for RMS Cloud</div></div>
<div class="window"><div class="bar"><i></i><i></i><i></i></div><pre>BODY</pre></div>
</body></html>"""


async def call() -> dict[str, Any]:
    """Run the installed server over stdio against the fake RMS and call one tool."""
    with fake_rms() as origin:
        async with Client(stdio_params(RMS_BASE_URL=origin)) as client:
            result = await client.call_tool(TOOL, ARGS)
    text = result.content[0].text  # type: ignore[union-attr]
    data: dict[str, Any] = json.loads(text)
    return data


def body(data: dict[str, Any]) -> str:
    """Return the call line and the reply, trimmed to the fields a person reads first."""
    rows = [json.dumps({k: row[k] for k in KEEP}) for row in data["accounts"]]
    accounts = ",\n".join(f"    {row}" for row in rows)
    shown = f'{{\n  "total_owing": {data["total_owing"]},\n  "accounts": [\n{accounts}\n  ]\n}}'
    line = f"{TOOL}(reservation_ids={ARGS['reservation_ids']})"
    return f'<span class="call">&gt; {html.escape(line)}</span>\n{html.escape(shown)}'


def main() -> None:
    """Render the page and screenshot it at 2560 x 1280."""
    page = PAGE.replace("BODY", body(anyio.run(call)))
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "hero.html"
        source.write_text(page, encoding="utf-8")
        screenshot(source, HERE / "hero.png", (1280, 640))


if __name__ == "__main__":
    main()
