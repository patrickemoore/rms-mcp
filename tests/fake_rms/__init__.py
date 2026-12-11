"""An in-memory stand-in for the RMS Cloud REST API, built from the public spec and fake data."""

from tests.fake_rms.app import create_app
from tests.fake_rms.auth import (
    AGENT_ID,
    AGENT_PASSWORD,
    CLIENT_ID,
    CLIENT_PASSWORD,
    MODULE,
    FakeState,
)
from tests.fake_rms.pii import NAME_MARKER, PII_MARKER

__all__ = [
    "AGENT_ID",
    "AGENT_PASSWORD",
    "CLIENT_ID",
    "CLIENT_PASSWORD",
    "MODULE",
    "NAME_MARKER",
    "PII_MARKER",
    "FakeState",
    "create_app",
]
