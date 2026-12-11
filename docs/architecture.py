"""Draw docs/architecture.svg and its 2x PNG (needs Node with Playwright) in the house format."""

import re
from pathlib import Path

from screenshot import screenshot

HERE = Path(__file__).parent
W, H, ICON = 1200, 420, 64
COL = (270, 490, 710, 930)  # 220 px apart
ROW = (120, 290)  # 170 px apart
INK, ACCENT, MUTED, GROUP, BORDER = "#1B1F2A", "#2563EB", "#64748B", "#CBD5E1", "#E2E8F0"
FONT = "Inter, &quot;Segoe UI&quot;, Helvetica, Arial, sans-serif"
Point = tuple[int, int]
HEAD = '<marker id="{}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7"'
HEAD += ' orient="auto"><path d="M0 0L10 5L0 10z" fill="{}"/></marker>'
HEADS = f"<defs>{HEAD.format('a', ACCENT)}{HEAD.format('m', MUTED)}</defs>"
NODES = (  # icon file, colour, column, row, label, tech
    ("user", INK, 0, 0, "Staff", "asks in plain words"),
    ("bot", INK, 1, 0, "AI client", "Claude or ChatGPT"),
    ("python", "#3776AB", 2, 0, "rms-mcp", "stdio or HTTPS"),
    ("hotel", INK, 3, 0, "RMS REST API", "GET and search only"),
    ("shield-check", INK, 2, 1, "Your sign-in", "OIDC, remote mode"),
)


def icon(name: str, colour: str, cx: int, cy: int) -> str:
    """Inline a 24 px source icon, scaled to 64 px and centred on (cx, cy)."""
    source = (HERE / "icons" / f"{name}.svg").read_text(encoding="utf-8")
    body = re.search(r"<svg[^>]*>(.*)</svg>", source, re.DOTALL)
    inner = re.sub(r"<title>.*?</title>", "", body.group(1) if body else "")
    if 'fill="none"' in source:  # Lucide outline icon
        paint = f'fill="none" stroke="{colour}" stroke-width="1.5" stroke-linecap="round"'
        paint += ' stroke-linejoin="round"'
    else:  # Simple Icons brand mark
        paint = f'fill="{colour}"'
    move = f"translate({cx - ICON // 2} {cy - ICON // 2}) scale({ICON / 24})"
    return f'<g transform="{move}" color="{colour}" {paint}>{inner.strip()}</g>'


def text(words: str, at: Point, *, size: int, colour: str, weight: int = 400) -> str:
    """Text centred on ``at`` x with its baseline at ``at`` y."""
    x, y = at
    style = f'font-size="{size}" font-weight="{weight}" fill="{colour}" text-anchor="middle"'
    return f'<text x="{x}" y="{y}" {style}>{words}</text>'


def node(spec: tuple[str, str, int, int, str, str]) -> str:
    """Icon, name under it, and the tech in muted type."""
    name, colour, col, row, label, tech = spec
    cx, cy = COL[col], ROW[row]
    under = cy + ICON // 2 + 12
    name_line = text(label, (cx, under + 13), size=14, colour=INK, weight=600)
    return (
        icon(name, colour, cx, cy) + name_line + text(tech, (cx, under + 31), size=12, colour=MUTED)
    )


def arrow(start: Point, end: Point, colour: str, caption: str = "") -> str:
    """Straight 2 px connector with a small filled head, caption above on white."""
    (x1, y1), (x2, y2) = start, end
    marker = "a" if colour == ACCENT else "m"
    line = f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{colour}" stroke-width="2"'
    line += f' marker-end="url(#{marker})"/>'
    if not caption:
        return line
    mid, wide = (x1 + x2) // 2, len(caption) * 7 + 8
    box = f'<rect x="{mid - wide // 2}" y="{y1 - 24}" width="{wide}" height="16" fill="#FFFFFF"/>'
    return line + box + text(caption, (mid, y1 - 12), size=12, colour=MUTED)


def svg() -> str:
    """Return the whole diagram."""
    gap = ICON // 2 + 10
    main = enumerate(("", "MCP", "HTTPS"))
    links = [arrow((COL[i] + gap, ROW[0]), (COL[i + 1] - gap, ROW[0]), ACCENT, c) for i, c in main]
    links.append(arrow((COL[2], ROW[0] + 88), (COL[2], ROW[1] - gap), MUTED))
    group = f'<rect x="850" y="48" width="160" height="168" rx="12" fill="none" stroke="{GROUP}"'
    group += ' stroke-width="1.5" stroke-dasharray="6 4"/>'
    group += f'<text x="862" y="68" font-size="12" fill="{MUTED}">RMS CLOUD</text>'
    card = f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" fill="#FFFFFF"'
    card += f' stroke="{BORDER}"/>'
    body = card + group + "".join(links) + "".join(node(n) for n in NODES)
    head = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
    head += f'viewBox="0 0 {W} {H}" font-family="{FONT}">'
    return f"{head}{HEADS}{body}</svg>\n"


if __name__ == "__main__":
    (HERE / "architecture.svg").write_text(svg(), encoding="utf-8")
    screenshot(HERE / "architecture.svg", HERE / "architecture.png", (W, H))
