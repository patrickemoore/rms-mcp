"""The fake's reservation search, single reservation and account."""

from typing import Any

import pytest

from tests.fake_check.helpers import fake_http
from tests.fake_rms import NAME_MARKER

pytestmark = pytest.mark.anyio
WEEK = {"propertyIds": [1], "arriveFrom": "2026-03-01T00:00:00", "arriveTo": "2026-03-08T23:59:59"}


async def _search(body: dict[str, Any], **params: Any) -> list[dict[str, Any]]:
    async with fake_http() as http:
        reply = await http.post(
            "/reservations/search", json=body, params={"modelType": "full", **params}
        )
    assert reply.status_code == 200, reply.text
    rows: list[dict[str, Any]] = reply.json()
    return rows


async def test_arrival_window() -> None:
    assert [r["id"] for r in await _search(WEEK)] == [1001, 1002, 1003, 1004, 1005]


async def test_status_filter_is_ignored_like_live() -> None:
    rows = await _search(WEEK | {"listOfStatus": ["arrived"], "reservationStatuses": ["Arrived"]})
    assert {r["status"] for r in rows} == {"Arrived", "Confirmed", "Cancelled", "NoShow"}


@pytest.mark.parametrize(
    ("body", "ids"),
    [
        ({"inhouseOnDate": "2026-03-04T00:00:00"}, [1002, 1003, 1004, 1005, 1006]),
        ({"departFrom": "2026-03-02T00:00:00", "departTo": "2026-03-02T23:59:59"}, [1008]),
        ({"cancelledFrom": "2026-02-01T00:00:00", "cancelledTo": "2026-02-28T23:59:59"}, [1004]),
        ({"groupReservationIds": [500]}, [1007]),
        (
            {
                "createdFrom": "2026-02-01T00:00:00",
                "createdTo": "2026-02-01T23:59:59",
                "propertyIds": [1],
            },
            None,
        ),
    ],
)
async def test_other_windows(body: dict[str, Any], ids: list[int] | None) -> None:
    rows = await _search(body)
    if ids is None:
        assert len(rows) == 8 - 2
    else:
        assert [r["id"] for r in rows] == ids


async def test_empty_body_is_400() -> None:
    async with fake_http() as http:
        assert (
            await http.post("/reservations/search", json={"propertyIds": []})
        ).status_code == 400
        assert (await http.post("/reservations/search", json=[1])).status_code == 400


async def test_search_pages_and_caps() -> None:
    april = {"arriveFrom": "2026-04-01T00:00:00", "arriveTo": "2026-04-30T23:59:59"}
    assert len(await _search(april, limit=500)) == 500
    assert len(await _search(april, limit=500, offset=500)) == 120
    assert len(await _search(april)) == 100
    async with fake_http() as http:
        assert (
            await http.post("/reservations/search", json=april, params={"limit": 5001})
        ).status_code == 400


async def test_model_types_trim_fields() -> None:
    basic = (await _search(WEEK, modelType="basic"))[0]
    lite = (await _search(WEEK, modelType="lite"))[0]
    assert "propertyId" not in basic
    assert NAME_MARKER not in str(basic)
    assert "notes" in basic
    assert "notes" not in lite
    assert "guestGiven" in (await _search(WEEK))[0]


async def test_single_reservation_is_array_of_one_and_account_has_balances() -> None:
    async with fake_http() as http:
        one = (await http.get("/reservations/1001", params={"modelType": "full"})).json()
        account = (await http.get("/reservations/1001/actualAccount")).json()
        missing = await http.get("/reservations/9")
    assert [r["id"] for r in one] == [1001]
    assert account["arBalance"] == 120.5
    assert account["accommodationBalance"] == 300.0
    assert missing.status_code == 404
