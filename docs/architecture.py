"""Draw docs/architecture.svg by hand (uv run python docs/architecture.py): fixed grid, white card."""

import base64
from pathlib import Path

HERE = Path(__file__).parent
ICON, W, H = 64, 760, 318
ROW, SUB = 84, 238  # icon centre lines for the main row and the support row
COLS = (150, 400, 650)  # icon centre x for client, server, RMS
SPLIT = 110  # support icons sit this far left and right of the server
INK, MUTED, LINE = "#1f2937", "#6b7280", "#9ca3af"
CLOUD = "M18 50a14 14 0 0 1 2-27.8A20 20 0 0 1 58 18a16 16 0 0 1 -2 32z"  # 64x64 generic cloud
PERSON = "M32 8a11 11 0 1 0 0 22a11 11 0 1 0 0-22zM12 56c0-12 9-20 20-20s20 8 20 20z"
KEY = "M6 32a12 12 0 1 0 24 0a12 12 0 1 0-24 0zM14 32a4 4 0 1 0 8 0a4 4 0 1 0-8 0zM30 29h28v13h-5v-7h-4v5h-5v-5h-14z"


def png(name: str, cx: int, cy: int) -> str:
    """Inline a PNG icon centred on (cx, cy)."""
    data = base64.b64encode((HERE / "icons" / f"{name}.png").read_bytes()).decode()
    x, y = cx - ICON // 2, cy - ICON // 2
    return f'<image x="{x}" y="{y}" width="{ICON}" height="{ICON}" href="data:image/png;base64,{data}"/>'


def path(d: str, cx: int, cy: int, *, fill: str) -> str:
    """Place a 64x64 vector icon centred on (cx, cy)."""
    x, y = cx - ICON // 2, cy - ICON // 2
    style = (
        f'fill="{fill}" stroke="{INK}" stroke-width="3" stroke-linejoin="round" fill-rule="evenodd"'
    )
    return f'<path transform="translate({x} {y})" d="{d}" {style}/>'


def label(text: str, cx: int, cy: int, *, size: int = 15, colour: str = INK) -> str:
    """Centred text."""
    return f'<text x="{cx}" y="{cy}" font-size="{size}" fill="{colour}" text-anchor="middle">{text}</text>'


def arrow(x1: int, x2: int, caption: str) -> str:
    """Horizontal arrow between two icons on the main row, captioned above."""
    line = f'<line x1="{x1}" y1="{ROW}" x2="{x2}" y2="{ROW}" stroke="{LINE}" stroke-width="2" marker-end="url(#a)"/>'
    return line + label(caption, (x1 + x2) // 2, ROW - 12, size=13, colour=MUTED)


def nodes() -> list[str]:
    """Icons and their labels."""
    client, server, rms = COLS
    gap = ICON // 2 + 22
    return [
        png("client", client, ROW),
        label("MCP client", client, ROW + gap),
        label("Claude, ChatGPT, …", client, ROW + gap + 18, size=12, colour=MUTED),
        png("python", server, ROW),
        label("rms-mcp", server, ROW + gap),
        label("your computer or cloud", server, ROW + gap + 18, size=12, colour=MUTED),
        path(CLOUD, rms, ROW, fill="#e0f2fe"),
        label("RMS REST API", rms, ROW + gap),
        label("restapiNN.rmscloud.com", rms, ROW + gap + 18, size=12, colour=MUTED),
        *support(server - SPLIT, KEY, "#fef3c7", ("RMS credential", "one per organisation")),
        *support(server + SPLIT, PERSON, "#ede9fe", ("Your sign-in provider", "remote mode only")),
    ]


def support(cx: int, icon: str, fill: str, text: tuple[str, str]) -> list[str]:
    """Draw a support icon on the lower row with a two-line label under it."""
    under = SUB + ICON // 2 + 20
    return [
        path(icon, cx, SUB, fill=fill),
        label(text[0], cx, under, size=13),
        label(text[1], cx, under + 17, size=12, colour=MUTED),
    ]


def connectors() -> list[str]:
    """Arrows on the main row and the tree line down to the support row."""
    client, server, rms = COLS
    pad = ICON // 2 + 14
    top, bar = ROW + ICON // 2 + 52, SUB - ICON // 2 - 22
    left, right = server - SPLIT, server + SPLIT
    tree = f"M{server} {top} V{bar} M{left} {SUB - ICON // 2 - 8} V{bar} H{right} V{SUB - ICON // 2 - 8}"
    return [
        arrow(client + pad, server - pad, "stdio or HTTPS"),
        arrow(server + pad, rms - pad, "GET and search only"),
        f'<path d="{tree}" fill="none" stroke="{LINE}" stroke-width="2"/>',
    ]


def svg() -> str:
    """Return the whole drawing on a white rounded card."""
    head = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        'font-family="Inter, Segoe UI, Helvetica, Arial, sans-serif">'
        '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
        f'orient="auto"><path d="M0 0L10 5L0 10z" fill="{LINE}"/></marker></defs>'
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="#fff" stroke="#e5e7eb"/>'
    )
    return head + "".join(connectors() + nodes()) + "</svg>\n"


if __name__ == "__main__":
    (HERE / "architecture.svg").write_text(svg(), encoding="utf-8")
