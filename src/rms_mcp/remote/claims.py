"""Check an ID token's claims and turn them into the signed-in user's identity.

The ID token comes straight from the provider's token endpoint over TLS, so, as OpenID
Connect Core 1.0 section 3.1.3.7 allows, TLS stands in for checking its signature. Every
other required check (issuer, audience, expiry, nonce) is made here.
"""

import base64
import binascii
import json
import time
from dataclasses import dataclass
from typing import Any

SKEW = 120


class SignInError(Exception):
    """The provider's answer can't be trusted or doesn't name an allowed user."""


@dataclass(frozen=True, slots=True)
class Identity:
    """Who signed in, as the OIDC provider vouches."""

    email: str
    subject: str


def payload(id_token: str) -> dict[str, Any]:
    """Decode a compact JWT's payload without checking the signature (see module docstring)."""
    try:
        part = id_token.split(".")[1]
        body = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
    except (IndexError, ValueError, binascii.Error) as exc:
        msg = "the provider's ID token is malformed"
        raise SignInError(msg) from exc
    if not isinstance(body, dict):
        msg = "the provider's ID token is malformed"
        raise SignInError(msg)
    return body


def identity(
    claims: dict[str, Any], *, issuer: str, client_id: str, nonce: str, verified: bool
) -> Identity:
    """Return the identity if every check passes, else raise ``SignInError``."""
    audience = claims.get("aud")
    audiences = audience if isinstance(audience, list) else [audience]
    checks = {
        "issuer": str(claims.get("iss", "")).rstrip("/") == issuer.rstrip("/"),
        "audience": client_id in audiences,
        "authorized party": len(audiences) == 1 or claims.get("azp") == client_id,
        "expiry": float(claims.get("exp", 0)) > time.time() - SKEW,
        "nonce": claims.get("nonce") == nonce,
        "email": isinstance(claims.get("email"), str) and "@" in claims["email"],
        "verified email": not verified or claims.get("email_verified") in {True, "true"},
    }
    failed = [name for name, ok in checks.items() if not ok]
    if failed:
        msg = f"ID token failed checks: {', '.join(failed)}"
        raise SignInError(msg)
    return Identity(email=str(claims["email"]).strip().lower(), subject=str(claims.get("sub", "")))
