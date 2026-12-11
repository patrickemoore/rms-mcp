"""The fake's lookup endpoints: model types, required propertyId, paging."""

import pytest

from tests.fake_check.helpers import fake_http

pytestmark = pytest.mark.anyio


async def test_properties_lite_and_basic() -> None:
    async with fake_http() as http:
        lite = (await http.get("/properties", params={"modelType": "lite"})).json()
        basic = (await http.get("/properties")).json()
    assert lite[0] == {"id": 1, "name": "Example Bay Resort", "inactive": False}
    assert basic[0]["code"] == "EBR"
    assert [p["inactive"] for p in basic] == [False, False, True]


@pytest.mark.parametrize("path", ["/areas", "/categories"])
async def test_property_scoped_lookups_need_property(path: str) -> None:
    async with fake_http() as http:
        assert (await http.get(path)).status_code == 400


async def test_areas_page_with_limit_and_offset() -> None:
    async with fake_http() as http:
        first = (
            await http.get("/areas", params={"propertyId": 2, "limit": 20, "modelType": "lite"})
        ).json()
        rest = (
            await http.get("/areas", params={"propertyId": 2, "limit": 20, "offset": 20})
        ).json()
        default = (await http.get("/areas", params={"propertyId": 2})).json()
    assert len(first) == 20
    assert set(first[0]) == {"id", "name", "categoryId", "propertyId"}
    assert len(rest) == 12
    assert len(default) == 32


@pytest.mark.parametrize("limit", [0, 501])
async def test_lookup_limit_out_of_range_is_400(limit: int) -> None:
    async with fake_http() as http:
        assert (await http.get("/paymentModes", params={"limit": limit})).status_code == 400


@pytest.mark.parametrize(
    ("path", "count"), [("/paymentModes", 2), ("/marketSegments", 2), ("/bookingSources", 2)]
)
async def test_global_lookups(path: str, count: int) -> None:
    async with fake_http() as http:
        assert len((await http.get(path)).json()) == count


async def test_categories_for_property() -> None:
    async with fake_http() as http:
        rows = (await http.get("/categories", params={"propertyId": 1, "modelType": "lite"})).json()
    assert rows == [
        {"id": 21, "name": "Standard Room", "propertyId": 1},
        {"id": 22, "name": "Family Cabin", "propertyId": 1},
    ]
