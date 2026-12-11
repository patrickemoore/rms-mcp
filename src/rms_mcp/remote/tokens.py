"""Mint and read this server's sealed authorization codes and tokens.

Each carries the signed-in user's email. A session ends a fixed number of days after sign-in,
however often its tokens are refreshed, so users go back through the OIDC provider regularly.
"""

import time

from mcp.server.auth.provider import AccessToken, AuthorizationCode, RefreshToken
from mcp.shared.auth import OAuthToken

from rms_mcp.remote.sealing import Sealer

CODE_TTL, ACCESS_TTL = 120, 3600


class UserAccessToken(AccessToken):
    """An access token naming the user it was issued to."""

    email: str


class UserCode(AuthorizationCode):
    """An authorization code naming the user who signed in, and when their session ends."""

    email: str
    session_ends: int


class UserRefresh(RefreshToken):
    """A refresh token naming the user, and when their session ends."""

    email: str
    session_ends: int


def read_code(sealer: Sealer, code: str) -> UserCode | None:
    """Open an authorization code."""
    body = sealer.open("code", code)
    return UserCode(code=code, **body) if body else None


def read_access(sealer: Sealer, token: str) -> UserAccessToken | None:
    """Open an access token."""
    body = sealer.open("access", token)
    return UserAccessToken(token=token, **body) if body else None


def read_refresh(sealer: Sealer, token: str) -> UserRefresh | None:
    """Open a refresh token."""
    body = sealer.open("refresh", token)
    return UserRefresh(token=token, **body) if body else None


def issue(sealer: Sealer, grant: UserCode | UserRefresh, scopes: list[str]) -> OAuthToken:
    """Mint an access token (at most an hour) and a refresh token that both end with the session."""
    left = grant.session_ends - int(time.time())
    access_ttl = max(1, min(ACCESS_TTL, left))
    who = {"client_id": grant.client_id, "scopes": scopes, "resource": grant.resource}
    who |= {"email": grant.email, "subject": grant.subject}
    access = sealer.seal("access", {**who, "expires_at": int(time.time()) + access_ttl}, access_ttl)
    refresh = sealer.seal("refresh", {**who, "session_ends": grant.session_ends}, max(1, left))
    return OAuthToken(
        access_token=access, expires_in=access_ttl, scope=" ".join(scopes), refresh_token=refresh
    )
