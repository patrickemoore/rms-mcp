"""Remote settings from the environment."""

import base64

import pytest

from rms_mcp.remote.settings import RemoteConfigError, load_remote_settings

KEY = base64.b64encode(b"k" * 32).decode()
ENV = {
    "PUBLIC_URL": "https://mcp.test/",
    "OIDC_ISSUER": "https://idp.test/",
    "OIDC_CLIENT_ID": "id",
    "OIDC_CLIENT_SECRET": "secret",
    "SEAL_KEY": KEY,
    "ALLOWED_EMAILS": " Ann@Example.com , ",
}


def test_loads_and_normalises() -> None:
    s = load_remote_settings(ENV | {"ALLOWED_DOMAINS": "@Staff.Test"})
    assert (s.public_url, s.issuer, s.callback_url) == (
        "https://mcp.test",
        "https://idp.test",
        s.callback_url,
    )
    assert s.callback_url == "https://mcp.test/oauth/callback"
    assert s.allowed_emails == {"ann@example.com"}
    assert s.allowed_domains == {"staff.test"}
    assert (s.scopes, s.require_verified_email, s.session_days) == ("openid email", True, 7)


def test_allows_by_address_or_domain_only() -> None:
    s = load_remote_settings(ENV | {"ALLOWED_DOMAINS": "staff.test"})
    assert s.allows(" ANN@example.com")
    assert s.allows("bob@staff.test")
    assert not s.allows("bob@evilstaff.test")
    assert not s.allows("staff.test@evil.test")


def test_optional_values() -> None:
    extra = {
        "OIDC_SCOPES": "openid email profile",
        "OIDC_REQUIRE_VERIFIED_EMAIL": "FALSE",
        "SESSION_DAYS": "30",
    }
    s = load_remote_settings(ENV | extra)
    assert (s.scopes, s.require_verified_email, s.session_days) == (
        "openid email profile",
        False,
        30,
    )


def test_secrets_are_not_in_repr() -> None:
    assert "secret" not in repr(load_remote_settings(ENV))


def test_missing_values_are_named() -> None:
    with pytest.raises(RemoteConfigError, match="OIDC_ISSUER, SEAL_KEY"):
        load_remote_settings(ENV | {"OIDC_ISSUER": "", "SEAL_KEY": ""})


def test_empty_allowlist_is_refused() -> None:
    with pytest.raises(RemoteConfigError, match="ALLOWED_EMAILS or ALLOWED_DOMAINS"):
        load_remote_settings(ENV | {"ALLOWED_EMAILS": " , "})


@pytest.mark.parametrize("days", ["0", "91", "x", "-1"])
def test_bad_session_days(days: str) -> None:
    with pytest.raises(RemoteConfigError, match="SESSION_DAYS"):
        load_remote_settings(ENV | {"SESSION_DAYS": days})


@pytest.mark.parametrize("key", ["not base64!", base64.b64encode(b"short").decode()])
def test_bad_seal_key(key: str) -> None:
    with pytest.raises(RemoteConfigError, match="SEAL_KEY"):
        load_remote_settings(ENV | {"SEAL_KEY": key})


def test_reads_os_environ(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in ENV.items():
        monkeypatch.setenv(name, value)
    assert load_remote_settings().client_id == "id"
