"""Build the MCP server."""

from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from importlib.metadata import version
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from rms_mcp.rms import RmsClient
from rms_mcp.tools import register_all

NAME = "rms-mcp"

INSTRUCTIONS = """\
Read-only access to one RMS Cloud (hotel and accommodation property management) account.
Dates are YYYY-MM-DD in property local time. There is no hidden "today": always pass explicit dates.
Start with list_properties to learn property ids.
Areas are rooms, sites or units; categories are their types.
Reservations come back in a compact shape; payment modes, booking sources and market segments
are ids
you can name with the matching list_ tool. Guest contact details are never available.
Statuses include Arrived, Departed, Confirmed, Cancelled, NoShow and Pending.
Balances are not on a reservation: use get_reservation_balance or balances_owing
(totalOwing sums every balance).
Room-nights clip each stay to the period.
Occupancy % and revenue are not available from this server.
If a query matches too many reservations, narrow the date window or pick one property.
Tools return compact JSON; summarise it for the user rather than repeating it.
"""

ClientFactory = Callable[[], RmsClient]


def instructions(extra_file: str | None) -> str:
    """Return the generic instructions plus the operator's optional business notes."""
    if not extra_file:
        return INSTRUCTIONS
    notes = Path(extra_file).read_text(encoding="utf-8").strip()
    return f"{INSTRUCTIONS}\nNotes from this server's operator:\n{notes}\n"


def build_server(
    make_client: ClientFactory,
    notes_file: str | None = None,
    **auth: Any,  # noqa: ANN401
) -> MCPServer[RmsClient]:
    """Create a server whose tools share one ``RmsClient`` per run; ``auth`` is for remote mode."""
    server: MCPServer[RmsClient] = MCPServer(
        name=NAME,
        title="RMS Cloud",
        instructions=instructions(notes_file),
        version=version(NAME),
        lifespan=_lifespan(make_client),
        **auth,
    )
    register_all(server)
    return server


def _lifespan(
    make_client: ClientFactory,
) -> Callable[[MCPServer[Any]], AbstractAsyncContextManager[RmsClient]]:
    @asynccontextmanager
    async def lifespan(_: MCPServer[Any]) -> AsyncIterator[RmsClient]:
        async with make_client() as client:
            yield client

    return lifespan
