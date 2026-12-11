"""Token lifetimes are bounded by the session."""

import time

from rms_mcp.remote import tokens
from rms_mcp.remote.sealing import Sealer

SEALER = Sealer(b"k" * 32)


def grant(session_left: int) -> tokens.UserRefresh:
    return tokens.UserRefresh(
        token="t",
        client_id="c",
        scopes=[],
        email="a@b.test",
        session_ends=int(time.time()) + session_left,
    )


def test_access_token_lasts_an_hour_in_a_long_session() -> None:
    assert tokens.issue(SEALER, grant(86400), []).expires_in == tokens.ACCESS_TTL


def test_access_token_never_outlives_the_session() -> None:
    issued = tokens.issue(SEALER, grant(60), ["x"])
    assert issued.expires_in is not None
    assert issued.expires_in <= 60
    refresh = tokens.read_refresh(SEALER, str(issued.refresh_token))
    assert refresh is not None
    assert refresh.session_ends == grant(60).session_ends


def test_unknown_blobs_read_as_none() -> None:
    assert tokens.read_access(SEALER, "x") is None
    assert tokens.read_refresh(SEALER, "x") is None
    assert tokens.read_code(SEALER, "x") is None
