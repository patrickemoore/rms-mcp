"""HTTP behaviour of RmsClient: token use, discovery and errors."""

import json
from collections.abc import Callable

import httpx2
import pytest

from rms_mcp.rms import RmsClient, RmsError
from tests.conftest import make_settings
from tests.unit.stub import transport

pytestmark = pytest.mark.anyio
RMS = make_settings(base_url="https://rms.test")
XTEST = make_settings(base_url="https://x.test")


def stubbed(handler: Callable[[httpx2.Request], httpx2.Response]) -> RmsClient:
    return RmsClient(XTEST, transport=httpx2.MockTransport(handler))


async def test_search_refuses_non_search_path_before_sending() -> None:
    sent: list[httpx2.Request] = []
    async with RmsClient(RMS, transport=transport(sent.append)) as client:
        with pytest.raises(RmsError, match="only reads"):
            await client.search("reservations", {})
    assert sent == []


async def test_token_sent_and_credentials_posted_once() -> None:
    sent: list[httpx2.Request] = []
    async with RmsClient(RMS, transport=transport(sent.append)) as client:
        await client.get("properties")
        await client.get("areas", {"propertyId": 1, "skip": None})
    auth = json.loads(sent[0].content)
    agent = {"agentId": 2, "agentPassword": "ap", "clientId": 1, "clientPassword": "cp"}
    assert auth == agent | {"moduleType": ["datawarehouse"], "useTrainingDatabase": False}
    assert [r.url.path for r in sent] == ["/authToken", "/properties", "/areas"]
    assert str(sent[2].url) == "https://rms.test/areas?propertyId=1"


async def test_retries_once_with_fresh_token_on_401() -> None:
    tokens = iter(["stale", "tok"])

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/authToken":
            body = {"token": next(tokens), "expiryDate": "2099-01-01 00:00:00"}
            return httpx2.Response(200, json=body)
        ok = request.headers["authtoken"] == "tok"
        return httpx2.Response(200 if ok else 401, json=[] if ok else {"message": "expired"})

    async with stubbed(handler) as c:
        assert await c.get("areas") == []


async def test_discovers_base_url() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "restapi12.rmscloud.com":
            assert request.url.path == "/clienturl/1"
            return httpx2.Response(200, text='"https://rms.test/"')
        return transport().handle_request(request)

    async with RmsClient(make_settings(), transport=httpx2.MockTransport(handler)) as client:
        assert (await client.get("properties"))[0]["id"] == 1


async def test_network_failure_and_failed_discovery() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "restapi12.rmscloud.com":
            return httpx2.Response(403, json={"error": "blocked"})
        raise httpx2.ConnectError("boom", request=request)

    async with RmsClient(make_settings(), transport=httpx2.MockTransport(handler)) as client:
        with pytest.raises(RmsError, match=r"403.*blocked"):
            await client.get("areas")
    async with stubbed(handler) as c:
        with pytest.raises(RmsError, match="Could not reach RMS: ConnectError"):
            await c.get("areas")
