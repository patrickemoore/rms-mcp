"""Settings for remote mode, read from the environment.

Access is closed by default: with no allowlist, nobody can sign in.
"""

import base64
import binascii
import os
from dataclasses import dataclass, field
from typing import Any

from rms_mcp.config import ConfigError

NO_ALLOWLIST = "remote mode needs ALLOWED_EMAILS or ALLOWED_DOMAINS (comma separated)"
REQUIRED = ("PUBLIC_URL", "OIDC_ISSUER", "OIDC_CLIENT_ID", "OIDC_CLIENT_SECRET", "SEAL_KEY")


class RemoteConfigError(ConfigError):
    """Remote mode is misconfigured; the message says how to fix it."""


@dataclass(frozen=True, slots=True)
class RemoteSettings:
    """Where this server lives, which OIDC provider signs users in, and who may."""

    public_url: str
    issuer: str
    client_id: str
    client_secret: str = field(repr=False)
    seal_key: bytes = field(repr=False)
    allowed_emails: frozenset[str] = frozenset()
    allowed_domains: frozenset[str] = frozenset()
    scopes: str = "openid email"
    require_verified_email: bool = True
    session_days: int = 7

    @property
    def callback_url(self) -> str:
        """Redirect URI to register with the OIDC provider."""
        return f"{self.public_url}/oauth/callback"

    def allows(self, email: str) -> bool:
        """Whether ``email`` may use the server, by exact address or by domain."""
        email = email.strip().lower()
        return email in self.allowed_emails or email.rpartition("@")[2] in self.allowed_domains


def load_remote_settings(env: dict[str, str] | None = None) -> RemoteSettings:
    """Read remote settings; ``SEAL_KEY`` is 32 random bytes, base64 encoded."""
    values = dict(os.environ) if env is None else env
    missing = [name for name in REQUIRED if not values.get(name)]
    if missing:
        msg = f"remote mode needs {', '.join(missing)}"
        raise RemoteConfigError(msg)
    emails, domains = _set(values, "ALLOWED_EMAILS"), _set(values, "ALLOWED_DOMAINS")
    if not emails and not domains:
        raise RemoteConfigError(NO_ALLOWLIST)
    return RemoteSettings(
        public_url=values["PUBLIC_URL"].rstrip("/"),
        issuer=values["OIDC_ISSUER"].rstrip("/"),
        client_id=values["OIDC_CLIENT_ID"],
        client_secret=values["OIDC_CLIENT_SECRET"],
        seal_key=_key(values["SEAL_KEY"]),
        **_options(values, emails, domains),
    )


def _options(
    values: dict[str, str], emails: frozenset[str], domains: frozenset[str]
) -> dict[str, Any]:
    return {
        "allowed_emails": emails,
        "allowed_domains": domains,
        "scopes": values.get("OIDC_SCOPES") or "openid email",
        "require_verified_email": values.get("OIDC_REQUIRE_VERIFIED_EMAIL", "").lower() != "false",
        "session_days": _days(values.get("SESSION_DAYS", "7")),
    }


def _set(values: dict[str, str], name: str) -> frozenset[str]:
    items = values.get(name, "").split(",")
    return frozenset(item.strip().lower().lstrip("@") for item in items if item.strip())


def _days(raw: str) -> int:
    if not raw.isdigit() or not 1 <= int(raw) <= 90:  # noqa: PLR2004 - documented range
        msg = "SESSION_DAYS must be a whole number from 1 to 90"
        raise RemoteConfigError(msg)
    return int(raw)


def _key(encoded: str) -> bytes:
    msg = "SEAL_KEY must be 32 random bytes, base64 encoded"
    try:
        key = base64.b64decode(encoded, validate=True)
    except binascii.Error as exc:
        raise RemoteConfigError(msg) from exc
    if len(key) != 32:  # noqa: PLR2004 - AES-256
        raise RemoteConfigError(msg)
    return key
