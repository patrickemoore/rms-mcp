"""The read-only guard allows reads and refuses everything else."""

import pytest

from rms_mcp.rms import RmsError
from rms_mcp.rms.guard import check_read_only


@pytest.mark.parametrize(
    ("method", "path"), [("GET", "areas"), ("POST", "/reservations/search"), ("POST", "authToken")]
)
def test_guard_allows_reads(method: str, path: str) -> None:
    check_read_only(method, path)


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "reservations"),
        ("PUT", "reservations/1"),
        ("DELETE", "areas/1"),
        ("POST", "search/x"),
        ("POST", "reservations/search/../1"),
        ("PATCH", "a/search"),
        ("POST", "reservations/../areas/search"),
    ],
)
def test_guard_refuses_writes(method: str, path: str) -> None:
    with pytest.raises(RmsError, match="only reads"):
        check_read_only(method, path)
