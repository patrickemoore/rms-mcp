"""HTTP behaviour of RmsClient: token use, discovery and errors."""

import json

import httpx2
import pytest

from rms_mcp.rms import RmsClient, RmsError
from tests.conftest import make_rms, make_settings
from tests.unit.stub import transport

pytestmark = pytest.mark.anyio


async def test_search_refuses_non_search_path_before_sending() -> None:
    sent: list[httpx2.Request] = []
    async with RmsClient(make_settings(base_url="https://rms.test"), transport=transport(sent.append)) as client:
        with pytest.raises(RmsError, match="only reads"):
            await client.search("reservations", {})
    assert sent == []


async def test_token_sent_and_credentials_posted_once() -> None:
    sent: list[httpx2.Request] = []
    async with RmsClient(make_settings(base_url="https://rms.test"), transport=transport(sent.append)) as client:
        await client.get("properties")
        await client.get("areas", {"propertyId": 1, "skip": None})
    auth = json.loads(sent[0].content)
    assert auth == {"agentId": 2, "agentPassword": "ap", "clientId": 1, "clientPassword": "cp",
                    "moduleType": ["datawarehouse"], "useTrainingDatabase": False}  # fmt: skip
    assert [r.url.path for r in sent] == ["/authToken", "/properties", "/areas"]
    assert str(sent[2].url) == "https://rms.test/areas?propertyId=1"


async def test_retries_once_with_fresh_token_on_401() -> None:
    tokens = iter(["stale", "tok"])

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/authToken":
            return httpx2.Response(200, json={"token": next(tokens), "expiryDate": "2099-01-01 00:00:00"})
        ok = request.headers["authtoken"] == "tok"
        return httpx2.Response(200 if ok else 401, json=[] if ok else {"message": "expired"})

    async with RmsClient(make_settings(base_url="https://x.test"), transport=httpx2.MockTransport(handler)) as c:
        assert await c.get("areas") == []


async def test_discovers_base_url() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "restapi12.rmscloud.com":
            assert request.url.path == "/clienturl/1"
            return httpx2.Response(200, text='"https://rms.test/"')
        return transport().handle_request(request)

    async with RmsClient(make_settings(), transport=httpx2.MockTransport(handler)) as client:
        assert (await client.get("properties"))[0]["id"] == 1


@pytest.mark.parametrize(
    ("status", "body", "match"),
    [(404, {"Message": "nope"}, r"404 \(nothing exists.*\): nope"), (429, "slow", "429.*rate limit.*: slow"),
     (500, ["x"], r"500 \(unexpected response from RMS\)$")],
)  # fmt: skip
async def test_errors_are_readable(status: int, body: object, match: str) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/authToken":
            return httpx2.Response(200, json={"token": "t"})
        return httpx2.Response(status, json=body) if not isinstance(body, str) else httpx2.Response(status, text=body)

    async with RmsClient(make_settings(base_url="https://x.test"), transport=httpx2.MockTransport(handler)) as c:
        with pytest.raises(RmsError, match=match):
            await c.get("areas")


async def test_network_failure_and_failed_discovery() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "restapi12.rmscloud.com":
            return httpx2.Response(403, json={"error": "blocked"})
        raise httpx2.ConnectError("boom", request=request)

    async with RmsClient(make_settings(), transport=httpx2.MockTransport(handler)) as client:
        with pytest.raises(RmsError, match=r"403.*blocked"):
            await client.get("areas")
    async with RmsClient(make_settings(base_url="https://x.test"), transport=httpx2.MockTransport(handler)) as c:
        with pytest.raises(RmsError, match="Could not reach RMS: ConnectError"):
            await c.get("areas")


async def test_bad_credentials_surface_401() -> None:
    def handler(_: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(401, json={"message": "Invalid agent"})

    async with RmsClient(make_settings(base_url="https://x.test"), transport=httpx2.MockTransport(handler)) as c:
        with pytest.raises(RmsError, match=r"401.*Invalid agent"):
            await c.get("areas")
    assert make_rms().settings.base_url == "https://rms.test"
