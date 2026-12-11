"""Sign in to ``rms-mcp --remote`` like Claude or ChatGPT does, through the fake OIDC provider."""

import base64
import hashlib
import json
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx2

VERIFIER = "v" * 64
CHALLENGE = (
    base64.urlsafe_b64encode(hashlib.sha256(VERIFIER.encode()).digest()).rstrip(b"=").decode()
)
REDIRECT = "https://client.example/callback"


def query_of(url: str) -> dict[str, str]:
    """Flatten a URL's query string."""
    return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}


def _hop(http: httpx2.Client, url: str) -> str:
    response = http.get(url)
    assert response.status_code in {302, 303, 307}, response.text
    return str(response.headers["location"])


def sign_in(http: httpx2.Client, public: str) -> dict[str, str]:
    """Register, authorize, pass through the provider and back; return the query sent to the app."""
    body = {"redirect_uris": [REDIRECT], "token_endpoint_auth_method": "none", "client_name": "e2e"}
    client_id = http.post(f"{public}/register", json=body).json()["client_id"]
    query = {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": REDIRECT,
        "state": "s1",
    }
    query |= {"code_challenge": CHALLENGE, "code_challenge_method": "S256"}
    at_provider = _hop(http, str(httpx2.URL(f"{public}/authorize", params=query)))
    back_to_app = _hop(http, _hop(http, at_provider))
    assert back_to_app.startswith(REDIRECT), back_to_app
    return query_of(back_to_app) | {"client_id": client_id}


def tokens(http: httpx2.Client, public: str, granted: dict[str, str]) -> dict[str, Any]:
    """Swap the app's code for access and refresh tokens."""
    form = {"grant_type": "authorization_code", "code": granted["code"], "redirect_uri": REDIRECT}
    form |= {"client_id": granted["client_id"], "code_verifier": VERIFIER}
    response = http.post(f"{public}/token", data=form)
    assert response.status_code == 200, response.text
    result: dict[str, Any] = response.json()
    return result


def call_tool(
    http: httpx2.Client, public: str, token: str, name: str, args: dict[str, Any]
) -> httpx2.Response:
    """One tools/call over streamable HTTP with a bearer token."""
    body = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": args},
    }
    headers = {
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2025-06-18",
    }
    auth = {"Authorization": f"Bearer {token}"} if token else {}
    return http.post(f"{public}/mcp", json=body, headers=headers | auth)


def result_text(response: httpx2.Response) -> str:
    """The JSON-RPC result from a JSON or server-sent-events reply, as text."""
    if response.headers.get("content-type", "").startswith("text/event-stream"):
        data = [line[5:] for line in response.text.splitlines() if line.startswith("data:")]
        return json.dumps(json.loads(data[-1])["result"])
    return json.dumps(response.json()["result"])
