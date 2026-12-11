"""RMS error responses become readable messages."""

import httpx2
import pytest

from rms_mcp.rms import RmsError
from tests.conftest import make_rms
from tests.unit.rms.test_client import stubbed

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize(
    ("status", "body", "match"),
    [
        (404, {"Message": "nope"}, r"404 \(nothing exists.*\): nope"),
        (429, "slow", "429.*rate limit.*: slow"),
        (500, ["x"], r"500 \(unexpected response from RMS\)$"),
    ],
)
async def test_errors_are_readable(status: int, body: object, match: str) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/authToken":
            return httpx2.Response(200, json={"token": "t"})
        if isinstance(body, str):
            return httpx2.Response(status, text=body)
        return httpx2.Response(status, json=body)

    async with stubbed(handler) as c:
        with pytest.raises(RmsError, match=match):
            await c.get("areas")


async def test_bad_credentials_surface_401() -> None:
    def handler(_: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(401, json={"message": "Invalid agent"})

    async with stubbed(handler) as c:
        with pytest.raises(RmsError, match=r"401.*Invalid agent"):
            await c.get("areas")
    assert make_rms().settings.base_url == "https://rms.test"
