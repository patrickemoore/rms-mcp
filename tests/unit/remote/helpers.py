"""Drive the remote server's OAuth flow the way an MCP client and a user would."""

import base64
import dataclasses
import hashlib
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx2
from mcp.server.mcpserver import MCPServer
from starlette.testclient import TestClient

from rms_mcp.remote.app import build_remote_server
from rms_mcp.remote.settings import RemoteSettings
from tests.unit.remote.fake_idp import CLIENT_ID, CLIENT_SECRET, ISSUER, FakeIdP, claims_for

PUBLIC = "https://mcp.test"
SETTINGS = RemoteSettings(
    PUBLIC, ISSUER, CLIENT_ID, CLIENT_SECRET, b"k" * 32, frozenset({"ann@example.com"}), frozenset({"staff.test"})
)
VERIFIER = "v" * 64
CHALLENGE = base64.urlsafe_b64encode(hashlib.sha256(VERIFIER.encode()).digest()).rstrip(b"=").decode()
REDIRECT = "https://client.test/callback"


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


@contextmanager
def remote_client(idp: FakeIdP, **changes: Any) -> Iterator[TestClient]:
    """A test client for the remote server, with the OIDC provider faked."""
    settings = dataclasses.replace(SETTINGS, **changes)
    server = build_remote_server(settings, make_server, idp.transport())
    app = server.streamable_http_app(stateless_http=True, json_response=True, host="0.0.0.0")  # noqa: S104
    with TestClient(app, base_url=PUBLIC, follow_redirects=False) as client:
        yield client


def query_of(url: str) -> dict[str, str]:
    """Flatten a URL's query string."""
    return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}


def register(client: TestClient) -> str:
    """Dynamic client registration; returns the client id."""
    body = {"redirect_uris": [REDIRECT], "token_endpoint_auth_method": "none", "client_name": "test"}
    response = client.post("/register", json=body)
    assert response.status_code == 201, response.text
    return str(response.json()["client_id"])


def authorize(client: TestClient, client_id: str) -> dict[str, str]:
    """Start sign-in; returns the query of the URL the user is sent to at the provider."""
    query = {"response_type": "code", "client_id": client_id, "redirect_uri": REDIRECT, "state": "s1"}
    query |= {"code_challenge": CHALLENGE, "code_challenge_method": "S256"}
    response = client.get("/authorize", params=query)
    assert response.status_code == 302, response.text
    assert response.headers["location"].startswith(f"{ISSUER}/authorize?")
    return query_of(response.headers["location"])


def come_back(client: TestClient, idp: FakeIdP, email: str, **claims: Any) -> tuple[str, httpx2.Response]:
    """Register, sign in at the provider as ``email`` and follow its redirect back to the server."""
    client_id = register(client)
    upstream = authorize(client, client_id)
    idp.grant("idp-code", upstream["code_challenge"], claims_for(email, upstream["nonce"], **claims))
    return client_id, client.get("/oauth/callback", params={"code": "idp-code", "state": upstream["state"]})


def sign_in(client: TestClient, idp: FakeIdP, email: str = "ann@example.com") -> tuple[str, dict[str, Any]]:
    """Run the whole flow; returns the client id and the token response."""
    client_id, back = come_back(client, idp, email)
    form = {"grant_type": "authorization_code", "code": query_of(back.headers["location"])["code"]}
    form |= {"redirect_uri": REDIRECT, "client_id": client_id, "code_verifier": VERIFIER}
    response = client.post("/token", data=form)
    assert response.status_code == 200, response.text
    return client_id, response.json()


def call_tool(client: TestClient, token: str, name: str, arguments: dict[str, Any] | None = None) -> httpx2.Response:
    """Call one tool over streamable HTTP with a bearer token."""
    params = {"name": name, "arguments": arguments or {}}
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params}
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json, text/event-stream"}
    return client.post("/mcp", json=body, headers=headers | {"MCP-Protocol-Version": "2025-06-18"})
