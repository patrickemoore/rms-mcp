"""Fake of RMS's token login and regional base-URL discovery."""

import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse, PlainTextResponse, Response

AGENT_ID, AGENT_PASSWORD = 1001, "fake-agent-password"
CLIENT_ID, CLIENT_PASSWORD = 5001, "fake-client-password"
MODULE = "datawarehouse"
STAMP = "%Y-%m-%d %H:%M:%S"


@dataclass
class FakeState:
    """What a test can inspect or steer: tokens, call counts, refused writes, queued failures."""

    token_lifetime: timedelta = timedelta(hours=24)
    tokens: dict[str, datetime] = field(default_factory=dict)
    auth_calls: int = 0
    discovery_calls: int = 0
    writes: list[str] = field(default_factory=list)
    fail_next: list[int] = field(default_factory=list)
    requests: list[str] = field(default_factory=list)

    def valid(self, token: str | None) -> bool:
        """True for a token this fake issued that has not expired."""
        expiry = self.tokens.get(token or "")
        return expiry is not None and expiry > datetime.now(UTC)


def _module_ok(value: Any) -> bool:
    values = value if isinstance(value, list) else [value]
    return any(str(v).lower() == MODULE for v in values)


def _credentials_ok(body: Any) -> bool:
    if not isinstance(body, dict):
        return False
    pairs = ((body.get("agentId"), AGENT_ID), (body.get("clientId"), CLIENT_ID))
    ids_ok = all(str(given) == str(wanted) for given, wanted in pairs)
    passwords = (body.get("agentPassword"), body.get("clientPassword")) == (
        AGENT_PASSWORD,
        CLIENT_PASSWORD,
    )
    return ids_ok and passwords and _module_ok(body.get("moduleType"))


async def auth_token(request: Request) -> Response:
    """POST /authToken: 201 with a token and its UTC expiry, or 401."""
    state: FakeState = request.app.state.fake
    state.auth_calls += 1
    if not _credentials_ok(await request.json()):
        return JSONResponse(
            {"Message": "Authorization has been denied for this request."}, status_code=401
        )
    token = f"fake-rms-{secrets.token_hex(8)}"
    expiry = datetime.now(UTC) + state.token_lifetime
    state.tokens[token] = expiry
    allowed = [{"clientId": CLIENT_ID, "clientName": "Example Client"}]
    body = {
        "token": token,
        "expiryDate": expiry.strftime(STAMP),
        "rmsClientId": CLIENT_ID,
        "allowedProperties": allowed,
    }
    return JSONResponse(body, status_code=201)


async def state_view(request: Request) -> Response:
    """GET /_fake/state: counters for tests that run the fake in another process."""
    state: FakeState = request.app.state.fake
    keys = ("auth_calls", "discovery_calls", "writes", "requests")
    return JSONResponse({key: getattr(state, key) for key in keys})


async def client_url(request: Request) -> Response:
    """GET /clientUrl/{id}: the regional origin as plain text (this server's own), or 404."""
    state: FakeState = request.app.state.fake
    state.discovery_calls += 1
    if request.path_params["client_id"] != str(CLIENT_ID):
        return JSONResponse({"Message": "Client not found"}, status_code=404)
    return PlainTextResponse(str(request.base_url).rstrip("/"))
