"""A fake OIDC provider: discovery, and a token endpoint that checks PKCE, returns an ID token."""

import base64
import hashlib
import json
import time
from typing import Any
from urllib.parse import parse_qs

import httpx2

ISSUER = "https://idp.test"
CLIENT_ID, CLIENT_SECRET = "rms-client", "rms-secret"
DISCOVERY = {
    "issuer": ISSUER,
    "authorization_endpoint": f"{ISSUER}/authorize",
    "token_endpoint": f"{ISSUER}/token",
}


def jwt(claims: dict[str, Any]) -> str:
    """An unsigned compact JWT carrying ``claims`` (the server relies on TLS, not the signature)."""
    part = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    return f"e30.{part}.sig"


def claims_for(email: str, nonce: str, **extra: Any) -> dict[str, Any]:
    """Valid ID token claims for ``email``."""
    base = {
        "iss": ISSUER,
        "aud": CLIENT_ID,
        "sub": f"sub-{email}",
        "email": email,
        "email_verified": True,
    }
    return base | {"exp": time.time() + 300, "nonce": nonce} | extra


class FakeIdP:
    """Holds the codes the test has 'signed in' and answers like a real provider."""

    def __init__(self) -> None:
        """Start with no codes and the standard discovery document."""
        self.codes: dict[str, tuple[str, dict[str, Any]]] = {}
        self.discovery: dict[str, Any] = dict(DISCOVERY)

    def grant(self, code: str, challenge: str, claims: dict[str, Any]) -> None:
        """Make ``code`` redeemable with the verifier behind ``challenge``."""
        self.codes[code] = (challenge, claims)

    def transport(self) -> httpx2.MockTransport:
        """An HTTP transport that routes to this fake."""
        return httpx2.MockTransport(self._handle)

    def _handle(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/.well-known/openid-configuration":
            return httpx2.Response(200, json=self.discovery)
        form = {k: v[0] for k, v in parse_qs(request.content.decode()).items()}
        found = self.codes.get(form.get("code", ""))
        verifier = form.get("code_verifier", "").encode()
        digest = base64.urlsafe_b64encode(hashlib.sha256(verifier).digest()).rstrip(b"=").decode()
        secret_ok = (form.get("client_id"), form.get("client_secret")) == (CLIENT_ID, CLIENT_SECRET)
        if not found or found[0] != digest or not secret_ok:
            return httpx2.Response(400, json={"error": "invalid_grant"})
        return httpx2.Response(200, json={"access_token": "upstream", "id_token": jwt(found[1])})
