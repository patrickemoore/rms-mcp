"""The route the OIDC provider redirects back to after the user signs in."""

import time
from collections.abc import Awaitable, Callable
from typing import Any

from mcp.server.auth.provider import construct_redirect_uri
from starlette.requests import Request
from starlette.responses import PlainTextResponse, RedirectResponse, Response

from rms_mcp.remote import audit, tokens
from rms_mcp.remote.claims import Identity, SignInError
from rms_mcp.remote.provider import GateProvider

Handler = Callable[[Request], Awaitable[Response]]
EXPIRED = "This sign-in link has expired or is invalid. Start again from your AI app."
NOT_ALLOWED = "This account is not allowed to use this server. Ask its operator to add it."


def make_callback(provider: GateProvider) -> Handler:
    """Build the handler bound to ``provider``."""

    async def callback(request: Request) -> Response:
        query = request.query_params
        pending = provider.sealer.open("state", query.get("state", ""))
        if pending is None:
            return PlainTextResponse(EXPIRED, status_code=400)
        if "code" not in query:
            return _redirect(
                str(pending["redirect_uri"]), error="access_denied", state=pending["state"]
            )
        return await _finish(provider, pending, query["code"])

    return callback


async def _finish(provider: GateProvider, pending: dict[str, Any], code: str) -> Response:
    back, state = str(pending["redirect_uri"]), pending["state"]
    try:
        who = await provider.oidc.sign_in(
            code, verifier=pending["verifier"], nonce=pending["nonce"]
        )
    except SignInError as exc:
        audit.record("sign_in", outcome="failed", reason=str(exc))
        return _redirect(back, error="access_denied", error_description=str(exc), state=state)
    if not provider.settings.allows(who.email):
        audit.record("sign_in", outcome="denied", user=who.email)
        return _redirect(back, error="access_denied", error_description=NOT_ALLOWED, state=state)
    audit.record("sign_in", outcome="allowed", user=who.email, client=pending["client_id"])
    return _redirect(back, code=_seal_code(provider, pending, who), state=state)


def _seal_code(provider: GateProvider, pending: dict[str, Any], who: Identity) -> str:
    keep = (
        "client_id",
        "code_challenge",
        "redirect_uri",
        "redirect_uri_provided_explicitly",
        "resource",
    )
    body = {k: pending[k] for k in keep} | {"scopes": pending.get("scopes") or []}
    now = time.time()
    body |= {"email": who.email, "subject": who.subject, "expires_at": now + tokens.CODE_TTL}
    body["session_ends"] = int(now) + provider.settings.session_days * 86400
    return provider.sealer.seal("code", body, tokens.CODE_TTL)


def _redirect(base: str, **params: str | None) -> RedirectResponse:
    return RedirectResponse(construct_redirect_uri(base, **params), status_code=302)
