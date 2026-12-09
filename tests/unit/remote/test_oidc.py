"""The OIDC client's handling of awkward provider answers."""

import httpx2
import pytest

from rms_mcp.remote.claims import SignInError
from rms_mcp.remote.oidc import OIDCClient
from tests.unit.remote.fake_idp import FakeIdP
from tests.unit.remote.helpers import SETTINGS

pytestmark = pytest.mark.anyio


def client_for(handler: httpx2.MockTransport) -> OIDCClient:
    return OIDCClient(SETTINGS, handler)


async def test_discovery_is_fetched_once(idp: FakeIdP) -> None:
    seen: list[str] = []
    inner = idp.transport()

    def count(request: httpx2.Request) -> httpx2.Response:
        seen.append(request.url.path)
        return inner.handle_request(request)

    oidc = client_for(httpx2.MockTransport(count))
    await oidc.authorize_url(state="s", nonce="n", challenge="c")
    await oidc.authorize_url(state="s", nonce="n", challenge="c")
    assert seen == ["/.well-known/openid-configuration"]


async def test_plain_http_endpoint_is_refused(idp: FakeIdP) -> None:
    idp.discovery["authorization_endpoint"] = "http://idp.test/authorize"
    with pytest.raises(SignInError, match="HTTPS"):
        await client_for(idp.transport()).authorize_url(state="s", nonce="n", challenge="c")


async def test_loopback_http_is_allowed_for_local_testing(idp: FakeIdP) -> None:
    idp.discovery["authorization_endpoint"] = "http://127.0.0.1:9000/authorize"
    url = await client_for(idp.transport()).authorize_url(state="s", nonce="n", challenge="c")
    assert url.startswith("http://127.0.0.1:9000/authorize?")


async def test_provider_error_is_reported() -> None:
    oidc = client_for(httpx2.MockTransport(lambda _: httpx2.Response(503)))
    with pytest.raises(SignInError, match="HTTP 503"):
        await oidc.authorize_url(state="s", nonce="n", challenge="c")


async def test_non_object_answer_is_refused() -> None:
    oidc = client_for(httpx2.MockTransport(lambda _: httpx2.Response(200, json=[1])))
    with pytest.raises(SignInError, match="not a JSON object"):
        await oidc.authorize_url(state="s", nonce="n", challenge="c")


async def test_missing_id_token_is_explained(idp: FakeIdP) -> None:
    def handle(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/token":
            return httpx2.Response(200, json={"access_token": "x"})
        return httpx2.Response(200, json=idp.discovery)

    with pytest.raises(SignInError, match="no id_token"):
        await client_for(httpx2.MockTransport(handle)).sign_in("c", verifier="v", nonce="n")
