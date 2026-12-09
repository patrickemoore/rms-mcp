"""Audit helpers."""

import json
import logging
import sys

import pytest

from rms_mcp.remote import audit


def test_install_writes_bare_json_to_stdout_once(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(audit.LOG, "handlers", [])
    audit.install()
    audit.install()
    assert len(audit.LOG.handlers) == 1
    handler = audit.LOG.handlers[0]
    assert isinstance(handler, logging.StreamHandler)
    assert handler.stream is sys.stdout
    assert not audit.LOG.propagate


def test_record_line_shape(audit_lines: list[dict[str, object]]) -> None:
    audit.record("sign_in", user="a@b.test")
    assert audit_lines[0]["audit"] == "sign_in"
    assert audit_lines[0]["user"] == "a@b.test"
    assert str(audit_lines[0]["time"]).endswith("Z")


def test_long_arguments_are_clipped() -> None:
    clipped = audit._clip({"text": "x" * 5000})
    assert isinstance(clipped, str)
    assert clipped.endswith("...(truncated)")
    assert len(clipped) < audit.MAX_ARGS + 20


def test_short_arguments_are_kept() -> None:
    assert audit._clip({"a": 1}) == {"a": 1}
    assert json.dumps(audit._clip(None)) == "null"


def test_error_detection() -> None:
    assert audit._is_error({"isError": True})
    assert not audit._is_error({})
    assert not audit._is_error(None)
