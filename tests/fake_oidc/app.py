"""Discovery, an authorize endpoint for whoever ``/_fake/next`` names, a PKCE token endpoint."""

import base64
import hashlib
import json
import secrets
import time
from typing import Any
from urllib.parse import urlencode

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, RedirectResponse, Response
from starlette.routing import Route

CLIENT_ID, CLIENT_SECRET = "rms-client", "rms-secret"


def _issuer(request: Request) -> str:
    return str(request.base_url).rstrip("/")


async def discovery(request: Request) -> Response:
    """GET /.well-known/openid-configuration."""
    issuer = _issuer(request)
    return JSONResponse({"issuer": issuer, "authorization_endpoint": f"{issuer}/authorize",
                         "token_endpoint": f"{issuer}/token"})  # fmt: skip


async def next_user(request: Request) -> Response:
    """POST /_fake/next: the claims the next sign-in will carry (``email`` plus any overrides)."""
    request.app.state.next = await request.json()
    return JSONResponse({"ok": True})


async def authorize(request: Request) -> Response:
    """GET /authorize: sign in at once and send the browser back with a code."""
    query = request.query_params
    if query.get("client_id") != CLIENT_ID or query.get("code_challenge_method") != "S256":
        return JSONResponse({"error": "invalid_request"}, status_code=400)
    code = secrets.token_urlsafe(16)
    request.app.state.codes[code] = (
        query["code_challenge"],
        query.get("nonce", ""),
        dict(request.app.state.next),
    )
    back = urlencode({"code": code, "state": query.get("state", "")})
    return RedirectResponse(f"{query['redirect_uri']}?{back}", status_code=302)


def _jwt(claims: dict[str, Any]) -> str:
    part = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    return f"e30.{part}.sig"


def _digest(verifier: str) -> str:
    return (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    )


async def token(request: Request) -> Response:
    """POST /token: swap a code (with its PKCE verifier and the client secret) for an ID token."""
    form = await request.form()
    found = request.app.state.codes.pop(str(form.get("code", "")), None)
    secret_ok = (form.get("client_id"), form.get("client_secret")) == (CLIENT_ID, CLIENT_SECRET)
    if not found or found[0] != _digest(str(form.get("code_verifier", ""))) or not secret_ok:
        return JSONResponse({"error": "invalid_grant"}, status_code=400)
    _, nonce, extra = found
    email = extra.get("email", "")
    claims = {
        "iss": _issuer(request),
        "aud": CLIENT_ID,
        "sub": f"sub-{email}",
        "email_verified": True,
    }
    claims |= {"exp": time.time() + 300, "nonce": nonce} | extra
    return JSONResponse(
        {"access_token": "upstream", "token_type": "Bearer", "id_token": _jwt(claims)}
    )


def create_app() -> Starlette:
    """Build the fake provider; it signs in ``app.state.next`` (default nobody@example.invalid)."""
    app = Starlette(
        routes=[
            Route("/.well-known/openid-configuration", discovery),
            Route("/authorize", authorize),
            Route("/token", token, methods=["POST"]),
            Route("/_fake/next", next_user, methods=["POST"]),
        ]
    )
    app.state.next = {"email": "nobody@example.invalid"}
    app.state.codes = {}
    return app
