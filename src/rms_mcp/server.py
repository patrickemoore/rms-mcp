"""Build the MCP server."""

from importlib.metadata import version

from mcp.server.mcpserver import MCPServer

NAME = "rms-mcp"

INSTRUCTIONS = """\
Read-only access to one RMS Cloud (hotel and accommodation property management) account.
Dates are YYYY-MM-DD. There is no hidden "today": always pass explicit dates.
Tools return compact JSON; summarise it for the user rather than repeating it.
"""


def build_server() -> MCPServer:
    """Create the server. Tools are registered by ``rms_mcp.tools`` as they land."""
    return MCPServer(name=NAME, title="RMS Cloud", instructions=INSTRUCTIONS, version=version(NAME))
