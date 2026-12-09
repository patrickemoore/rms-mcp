"""Sealed blobs."""

from unittest.mock import patch

from rms_mcp.remote.sealing import Sealer

SEALER = Sealer(b"k" * 32)


def test_round_trip() -> None:
    assert SEALER.open("code", SEALER.seal("code", {"a": 1})) == {"a": 1}


def test_purpose_is_bound() -> None:
    assert SEALER.open("access", SEALER.seal("code", {"a": 1})) is None


def test_other_key_cannot_open() -> None:
    assert Sealer(b"x" * 32).open("code", SEALER.seal("code", {})) is None


def test_garbage_is_rejected() -> None:
    assert SEALER.open("code", "%%%") is None
    assert SEALER.open("code", "") is None


def test_expiry() -> None:
    token = SEALER.seal("code", {}, ttl=10)
    with patch("rms_mcp.remote.sealing.time.time", return_value=10**12):
        assert SEALER.open("code", token) is None
