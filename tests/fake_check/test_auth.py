"""The fake's login, discovery and token checks."""

from datetime import timedelta

import pytest

from tests.fake_check.helpers import LOGIN, fake_http
from tests.fake_rms import CLIENT_ID, create_app

pytestmark = pytest.mark.anyio


async def test_login_returns_token_and_utc_expiry() -> None:
    async with fake_http(login=False) as http:
        reply = await http.post("/authToken", json=LOGIN)
    assert reply.status_code == 201
    body = reply.json()
    assert body["token"].startswith("fake-rms-")
    assert len(body["expiryDate"]) == 19
    assert body["expiryDate"][10] == " "
    assert body["allowedProperties"][0]["clientId"] == CLIENT_ID


@pytest.mark.parametrize(
    "change",
    [{"agentPassword": "wrong"}, {"clientId": 1}, {"moduleType": ["pos"]}, {"agentId": None}],
)
async def test_login_refuses_bad_credentials(change: dict[str, object]) -> None:
    async with fake_http(login=False) as http:
        assert (await http.post("/authToken", json=LOGIN | change)).status_code == 401


async def test_login_accepts_module_as_plain_string() -> None:
    async with fake_http(login=False) as http:
        reply = await http.post("/authToken", json=LOGIN | {"moduleType": "Datawarehouse"})
    assert reply.status_code == 201


@pytest.mark.parametrize("path", [f"/clientUrl/{CLIENT_ID}", f"/clienturl/{CLIENT_ID}"])
async def test_discovery_returns_own_origin_as_text(path: str) -> None:
    app = create_app()
    async with fake_http(app, login=False) as http:
        reply = await http.get(path)
    assert app.state.fake.discovery_calls == 1
    assert reply.text == "https://restapi.test"
    assert reply.headers["content-type"].startswith("text/plain")


async def test_discovery_unknown_client_is_404() -> None:
    async with fake_http(login=False) as http:
        assert (await http.get("/clientUrl/42")).status_code == 404


async def test_data_calls_need_a_valid_token() -> None:
    async with fake_http(login=False) as http:
        assert (await http.get("/properties")).status_code == 401
        assert (await http.get("/properties", headers={"authtoken": "made-up"})).status_code == 401


async def test_expired_token_is_refused() -> None:
    app = create_app(token_lifetime=timedelta(seconds=-1))
    async with fake_http(app) as http:
        assert (await http.get("/properties")).status_code == 401
    assert app.state.fake.auth_calls == 1
