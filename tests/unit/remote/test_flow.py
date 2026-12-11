"""The full flow: register, sign in at the (fake) OIDC provider, get tokens, call tools."""

from tests.unit.remote.fake_idp import FakeIdP
from tests.unit.remote.helpers import (
    REDIRECT,
    authorize,
    call_tool,
    come_back,
    query_of,
    register,
    remote_client,
    sign_in,
)


def test_allowed_user_can_call_tools(idp: FakeIdP) -> None:
    with remote_client(idp) as client:
        _, tokens = sign_in(client, idp)
        response = call_tool(client, tokens["access_token"], "echo", {"text": "hello"})
    assert response.status_code == 200, response.text
    assert "hello" in response.text


def test_domain_allowlist_admits_whole_domain(idp: FakeIdP) -> None:
    with remote_client(idp) as client:
        _, tokens = sign_in(client, idp, "Bob@Staff.Test")
        assert call_tool(client, tokens["access_token"], "echo", {"text": "x"}).status_code == 200


def test_mcp_endpoint_requires_a_token(idp: FakeIdP) -> None:
    with remote_client(idp) as client:
        assert call_tool(client, "not-a-token", "echo").status_code == 401


def test_authorize_uses_pkce_and_nonce_upstream(idp: FakeIdP) -> None:
    with remote_client(idp) as client:
        upstream = authorize(client, register(client))
    assert upstream["redirect_uri"] == "https://mcp.test/oauth/callback"
    assert upstream["code_challenge_method"] == "S256"
    assert upstream["nonce"]
    assert upstream["scope"] == "openid email"


def test_user_not_on_allowlist_is_sent_back_denied(idp: FakeIdP) -> None:
    with remote_client(idp) as client:
        _, back = come_back(client, idp, "eve@elsewhere.test")
    result = query_of(back.headers["location"])
    assert back.headers["location"].startswith(REDIRECT)
    assert result["error"] == "access_denied"
    assert "code" not in result


def test_unverified_email_is_refused(idp: FakeIdP) -> None:
    with remote_client(idp) as client:
        _, back = come_back(client, idp, "ann@example.com", email_verified=False)
    assert "verified email" in query_of(back.headers["location"])["error_description"]


def test_cancelled_sign_in_goes_back_with_error(idp: FakeIdP) -> None:
    with remote_client(idp) as client:
        state = authorize(client, register(client))["state"]
        back = client.get("/oauth/callback", params={"error": "access_denied", "state": state})
    assert query_of(back.headers["location"]) == {"error": "access_denied", "state": "s1"}


def test_bad_provider_code_goes_back_with_error(idp: FakeIdP) -> None:
    with remote_client(idp) as client:
        state = authorize(client, register(client))["state"]
        back = client.get("/oauth/callback", params={"code": "wrong", "state": state})
    assert query_of(back.headers["location"])["error"] == "access_denied"


def test_forged_state_is_refused(idp: FakeIdP) -> None:
    with remote_client(idp) as client:
        response = client.get("/oauth/callback", params={"code": "x", "state": "forged"})
        assert response.status_code == 400


def test_refresh_rotates_tokens(idp: FakeIdP) -> None:
    with remote_client(idp) as client:
        client_id, tokens = sign_in(client, idp)
        form = {"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"]}
        form["client_id"] = client_id
        response = client.post("/token", data=form)
        assert response.status_code == 200, response.text
        fresh = response.json()["access_token"]
        assert call_tool(client, fresh, "echo", {"text": "x"}).status_code == 200


def test_removing_a_user_cuts_off_existing_tokens(idp: FakeIdP) -> None:
    with remote_client(idp) as client:
        client_id, tokens = sign_in(client, idp)
    with remote_client(idp, allowed_emails=frozenset()) as client:
        assert call_tool(client, tokens["access_token"], "echo", {"text": "x"}).status_code == 401
        form = {"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"]}
        form["client_id"] = client_id
        assert client.post("/token", data=form).status_code == 400
