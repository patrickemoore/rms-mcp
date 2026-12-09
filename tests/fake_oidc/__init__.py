"""A fake OpenID Connect provider that signs people in without a password, for remote-mode tests."""

from tests.fake_oidc.app import CLIENT_ID, CLIENT_SECRET, create_app

__all__ = ["CLIENT_ID", "CLIENT_SECRET", "create_app"]
