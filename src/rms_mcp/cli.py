"""Command line entry point: ``rms-mcp``."""

import argparse
import functools
import sys
from collections.abc import Sequence
from importlib.metadata import version

from mcp.server.mcpserver import MCPServer

from rms_mcp.config import ConfigError, load_settings
from rms_mcp.remote.app import build_remote_server
from rms_mcp.remote.settings import load_remote_settings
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
    parser.add_argument(
        "--http", action="store_true", help="serve streamable HTTP instead of stdio"
    )
    parser.add_argument("--host", default="127.0.0.1", help="HTTP bind address (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="HTTP port (default 8000)")
    parser.add_argument(
        "--remote", action="store_true", help="HTTP behind OIDC sign-in (see docs/remote.md)"
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    """Serve over stdio, streamable HTTP (``--http``) or signed-in HTTP (``--remote``)."""
    args = parse_args(argv)
    try:
        server = _server(remote=args.remote)
    except (ConfigError, OSError) as exc:
        sys.exit(f"{NAME}: {exc}")
    if args.remote:
        server.run("streamable-http", host=args.host, port=args.port, stateless_http=True)
    elif args.http:
        if args.host not in LOOPBACK:
            print(EXPOSED_WARNING, file=sys.stderr)  # noqa: T201
        server.run("streamable-http", host=args.host, port=args.port)
    else:
        server.run()


def _server(*, remote: bool = False) -> MCPServer[RmsClient]:
    settings = load_settings()
    make = functools.partial(build_server, lambda: RmsClient(settings), settings.instructions_file)
    return build_remote_server(load_remote_settings(), make) if remote else make()
