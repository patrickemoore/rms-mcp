"""Fixtures for remote mode: a fresh fake provider and a capture of audit lines."""

import json
import logging
from collections.abc import Iterator
from typing import Any

import pytest

from rms_mcp.remote.audit import LOG
from tests.unit.remote.fake_idp import FakeIdP


class _Collect(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[dict[str, Any]] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(json.loads(record.getMessage()))


@pytest.fixture
def idp() -> FakeIdP:
    """A fake OIDC provider with no codes granted yet."""
    return FakeIdP()


@pytest.fixture
def audit_lines() -> Iterator[list[dict[str, Any]]]:
    """Every audit line written during the test, decoded."""
    handler = _Collect()
    LOG.addHandler(handler)
    yield handler.lines
    LOG.removeHandler(handler)
