"""Screenshot a local SVG or HTML file at 2x with Playwright (needs Node with Playwright)."""

import subprocess
from pathlib import Path

SHOT = """const {chromium} = require("playwright"); (async () => {
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: WIDTH, height: HEIGHT}, deviceScaleFactor: 2});
  await p.goto("file://SRC"); await p.screenshot({path: "DST", omitBackground: true});
  await b.close(); })();"""


def screenshot(source: Path, target: Path, size: tuple[int, int]) -> None:
    """Write ``target`` as a PNG twice ``size``, keeping any transparent background."""
    js = SHOT.replace("WIDTH", str(size[0])).replace("HEIGHT", str(size[1]))
    js = js.replace("SRC", str(source.resolve())).replace("DST", str(target))
    subprocess.run(["node", "-e", js], check=True)  # noqa: S603, S607 - own script, Node on PATH
