"""Fail if any Python file exceeds 100 lines or any function exceeds 20 lines."""

import ast
import sys
from pathlib import Path

MAX_FILE, MAX_FUNC = 100, 20
ROOTS = ("src", "tests", "scripts", "docs", "infra")


def problems(path: Path) -> list[str]:
    """Return a message for each size rule ``path`` breaks."""
    text = path.read_text(encoding="utf-8")
    found = []
    if (lines := len(text.splitlines())) > MAX_FILE:
        found.append(f"{path}: {lines} lines (max {MAX_FILE})")
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            length = (node.end_lineno or node.lineno) - node.lineno + 1
            if length > MAX_FUNC:
                found.append(
                    f"{path}:{node.lineno} {node.name}() is {length} lines (max {MAX_FUNC})"
                )
    return found


def main() -> int:
    """Check every file under the source roots."""
    files = sorted(p for root in ROOTS for p in Path(root).rglob("*.py"))
    found = [msg for path in files for msg in problems(path)]
    print("\n".join(found) or f"{len(files)} files within size limits")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
