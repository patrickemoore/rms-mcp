"""Command line entry point: ``rms-mcp``."""

import argparse
import sys
from collections.abc import Sequence
from importlib.metadata import version

from mcp.server.mcpserver import MCPServer

from rms_mcp.config import ConfigError, load_settings
from rms_mcp.rms import RmsClient
from rms_mcp.server import NAME, build_server

LOOPBACK = {"127.0.0.1", "localhost", "::1"}
EXPOSED_WARNING = (
    "rms-mcp: warning: HTTP mode has no authentication of its own. Anyone who can reach this "
    "port can read your RMS data. Keep it on localhost or use --remote (see docs/remote.md)."
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command line options."""
    parser = argparse.ArgumentParser(prog=NAME, description="Read-only MCP server for RMS Cloud.")
    parser.add_argument("--version", action="version", version=f"{NAME} {version(NAME)}")
    parser.add_argument("--http", action="store_true", help="serve streamable HTTP instead of stdio")
    parser.add_argument("--host", default="127.0.0.1", help="HTTP bind address (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="HTTP port (default 8000)")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    """Run the server over stdio, or streamable HTTP with ``--http``."""
    args = parse_args(argv)
    try:
        server = _server()
    except (ConfigError, OSError) as exc:
        sys.exit(f"{NAME}: {exc}")
    if args.http:
        if args.host not in LOOPBACK:
            print(EXPOSED_WARNING, file=sys.stderr)  # noqa: T201
        server.run("streamable-http", host=args.host, port=args.port)
    else:
        server.run()


def _server() -> MCPServer[RmsClient]:
    settings = load_settings()
    return build_server(lambda: RmsClient(settings), settings.instructions_file)
