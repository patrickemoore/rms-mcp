"""The server's own OIDC client: code flow with PKCE against the operator's provider."""

from typing import Any
from urllib.parse import urlencode, urlsplit

import httpx2

from rms_mcp.remote.claims import Identity, SignInError, identity, payload
from rms_mcp.remote.settings import RemoteSettings

LOOPBACK = {"127.0.0.1", "localhost", "::1"}


def _secure(url: str) -> bool:
    """HTTPS, or plain HTTP to this machine only (for local testing)."""
    parts = urlsplit(url)
    return parts.scheme == "https" or (parts.scheme == "http" and parts.hostname in LOOPBACK)


class OIDCClient:
    """Discovers the provider, builds sign-in URLs and swaps codes for a verified identity."""

    def __init__(
        self, settings: RemoteSettings, transport: httpx2.AsyncBaseTransport | None = None
    ) -> None:
        """``transport`` is for tests."""
        self._settings, self._transport = settings, transport
        self._metadata: dict[str, Any] | None = None

    async def authorize_url(self, *, state: str, nonce: str, challenge: str) -> str:
        """Where to send the user to sign in at the provider."""
        s = self._settings
        query = {"client_id": s.client_id, "redirect_uri": s.callback_url, "response_type": "code"}
        query |= {"scope": s.scopes, "state": state, "nonce": nonce}
        query |= {"code_challenge": challenge, "code_challenge_method": "S256"}
        return f"{await self._endpoint('authorization_endpoint')}?{urlencode(query)}"

    async def sign_in(self, code: str, *, verifier: str, nonce: str) -> Identity:
        """Swap the provider's code for tokens and return who signed in."""
        s = self._settings
        form = {"grant_type": "authorization_code", "code": code, "redirect_uri": s.callback_url}
        form |= {
            "code_verifier": verifier,
            "client_id": s.client_id,
            "client_secret": s.client_secret,
        }
        data = await self._json("POST", await self._endpoint("token_endpoint"), data=form)
        claims = payload(_id_token(data))
        checks = {"issuer": s.issuer, "client_id": s.client_id, "nonce": nonce}
        return identity(claims, verified=s.require_verified_email, **checks)

    async def _endpoint(self, name: str) -> str:
        if self._metadata is None:
            self._metadata = await self._json(
                "GET", f"{self._settings.issuer}/.well-known/openid-configuration"
            )
        url = self._metadata.get(name)
        if not isinstance(url, str) or not _secure(url):
            msg = f"the provider's discovery document has no HTTPS (or loopback) {name}"
            raise SignInError(msg)
        return url

    async def _json(
        self, method: str, url: str, data: dict[str, str] | None = None
    ) -> dict[str, Any]:
        async with httpx2.AsyncClient(transport=self._transport, timeout=30.0) as http:
            response = await http.request(method, url, data=data)
        if response.is_error:
            msg = f"the provider answered HTTP {response.status_code} at {url}"
            raise SignInError(msg)
        body = response.json()
        if not isinstance(body, dict):
            msg = f"the provider's answer at {url} was not a JSON object"
            raise SignInError(msg)
        return body


def _id_token(data: dict[str, Any]) -> str:
    token = data.get("id_token")
    if not isinstance(token, str):
        msg = "the provider's token response had no id_token; is 'openid' in OIDC_SCOPES?"
        raise SignInError(msg)
    return token
