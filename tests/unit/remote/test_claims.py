"""ID token claim checks."""

from typing import Any

import pytest

from rms_mcp.remote.claims import SignInError, identity, payload
from tests.unit.remote.fake_idp import CLIENT_ID, ISSUER, claims_for, jwt


def check(claims: dict[str, Any], *, verified: bool = True) -> str:
    return identity(claims, issuer=ISSUER, client_id=CLIENT_ID, nonce="n", verified=verified).email


def test_valid_claims_give_lowercase_email() -> None:
    assert check(claims_for("Ann@Example.com", "n")) == "ann@example.com"


def test_issuer_trailing_slash_is_ignored() -> None:
    assert check(claims_for("a@b.test", "n", iss=f"{ISSUER}/"))


@pytest.mark.parametrize(
    ("extra", "failure"),
    [
        ({"iss": "https://other.test"}, "issuer"),
        ({"aud": "someone-else"}, "audience"),
        ({"aud": [CLIENT_ID, "other"]}, "authorized party"),
        ({"exp": 1}, "expiry"),
        ({"nonce": "replayed"}, "nonce"),
        ({"email": None}, "email"),
        ({"email": "no-at-sign"}, "email"),
        ({"email_verified": "false"}, "verified email"),
    ],
)
def test_each_check_can_fail(extra: dict[str, Any], failure: str) -> None:
    with pytest.raises(SignInError, match=failure):
        check(claims_for("a@b.test", "n") | extra)


def test_multiple_audiences_need_matching_azp() -> None:
    assert check(claims_for("a@b.test", "n", aud=[CLIENT_ID, "x"], azp=CLIENT_ID))


def test_unverified_email_allowed_when_operator_turns_check_off() -> None:
    claims = claims_for("a@b.test", "n")
    del claims["email_verified"]
    assert check(claims, verified=False) == "a@b.test"


def test_payload_decodes_jwt() -> None:
    assert payload(jwt({"sub": "x"})) == {"sub": "x"}


@pytest.mark.parametrize("token", ["nodots", "a.!!!.c", "a.W10.c"])
def test_malformed_tokens_are_refused(token: str) -> None:
    with pytest.raises(SignInError, match="malformed"):
        payload(token)
