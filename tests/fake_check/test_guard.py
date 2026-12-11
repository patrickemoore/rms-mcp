"""The fake refuses and records anything that is not a read."""

import pytest

from tests.fake_check.helpers import fake_http
from tests.fake_rms import create_app

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/reservations"),
        ("PUT", "/reservations/1001"),
        ("PATCH", "/reservations/1001"),
        ("DELETE", "/areas"),
    ],
)
async def test_writes_are_refused_and_recorded(method: str, path: str) -> None:
    app = create_app()
    async with fake_http(app) as http:
        assert (await http.request(method, path, json={})).status_code == 405
    assert app.state.fake.writes == [f"{method} {path}"]


async def test_queued_failure_is_returned_once() -> None:
    app = create_app()
    app.state.fake.fail_next.append(429)
    async with fake_http(app) as http:
        assert (await http.get("/properties")).status_code == 429
        assert (await http.get("/properties")).status_code == 200


async def test_unknown_paths_are_404() -> None:
    async with fake_http() as http:
        assert (await http.get("/guests/1")).status_code == 404
        assert (await http.post("/guests/search", json={"x": 1})).status_code == 404
        assert (await http.get("/reservations/1001/receipts")).status_code == 404
        assert (await http.get("/reservations/abc")).status_code == 404


async def test_requests_are_logged() -> None:
    app = create_app()
    async with fake_http(app) as http:
        await http.get("/paymentModes")
    assert app.state.fake.requests == ["GET /paymentModes"]


async def test_state_view_reports_counters() -> None:
    async with fake_http() as http:
        await http.delete("/areas")
        state = (await http.get("/_fake/state")).json()
    assert state["auth_calls"] == 1
    assert state["writes"] == ["DELETE /areas"]
