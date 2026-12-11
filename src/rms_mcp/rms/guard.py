"""The read-only guard, and the one POST body that is not a search."""

from typing import Any

from rms_mcp.config import Settings
from rms_mcp.rms.errors import ReadOnlyError

AUTH_PATH = "authToken"


def check_read_only(method: str, path: str) -> None:
    """Raise unless the call is a GET, a POST to a search path, or the token request."""
    clean = path.split("?", 1)[0].strip("/")
    if ".." in clean.split("/"):
        raise ReadOnlyError(method, path)
    allowed = method == "GET" or (
        method == "POST" and (clean.endswith("/search") or clean == AUTH_PATH)
    )
    if not allowed:
        raise ReadOnlyError(method, path)


def token_body(s: Settings) -> dict[str, Any]:
    """Build the ``POST /authToken`` body for the organisation credential."""
    return {
        "agentId": s.agent_id,
        "agentPassword": s.agent_password,
        "clientId": s.client_id,
        "clientPassword": s.client_password,
        "moduleType": [s.module_type],
        "useTrainingDatabase": s.training,
    }
