"""A stand-in for the RMS tool server, so the OAuth layer is tested on its own."""

from typing import Any

from mcp.server.mcpserver import MCPServer


def make_server(**auth: Any) -> MCPServer[Any]:
    """A stand-in tool server: ``echo`` returns its input, ``boom`` fails."""
    server: MCPServer[Any] = MCPServer("rms-mcp", **auth)

    @server.tool()
    def echo(text: str) -> str:
        return text

    @server.tool()
    def boom() -> str:
        raise RuntimeError

    return server
