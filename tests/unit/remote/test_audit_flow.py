"""Audit lines written by real sign-ins and tool calls."""

from typing import Any

from tests.unit.remote.fake_idp import FakeIdP
from tests.unit.remote.helpers import call_tool, come_back, remote_client, sign_in


def test_tool_call_is_logged_with_user_and_arguments_not_result(
    idp: FakeIdP, audit_lines: list[dict[str, Any]]
) -> None:
    with remote_client(idp) as client:
        _, tokens = sign_in(client, idp)
        call_tool(client, tokens["access_token"], "echo", {"text": "secret-result"})
    calls = [line for line in audit_lines if line["audit"] == "tool_call"]
    assert len(calls) == 1
    assert calls[0]["user"] == "ann@example.com"
    assert calls[0]["tool"] == "echo"
    assert calls[0]["arguments"] == {"text": "secret-result"}
    assert calls[0]["outcome"] == "ok"
    assert set(calls[0]) == {"audit", "time", "user", "client", "tool", "arguments", "outcome"}


def test_failing_tool_is_still_logged(idp: FakeIdP, audit_lines: list[dict[str, Any]]) -> None:
    with remote_client(idp) as client:
        _, tokens = sign_in(client, idp)
        call_tool(client, tokens["access_token"], "boom")
    calls = [
        (line["tool"], line["outcome"]) for line in audit_lines if line["audit"] == "tool_call"
    ]
    assert calls == [("boom", "error")]


def test_sign_ins_are_logged_allowed_and_denied(
    idp: FakeIdP, audit_lines: list[dict[str, Any]]
) -> None:
    with remote_client(idp) as client:
        sign_in(client, idp)
        come_back(client, idp, "eve@elsewhere.test")
    outcomes = [
        (line["outcome"], line.get("user")) for line in audit_lines if line["audit"] == "sign_in"
    ]
    assert outcomes == [("allowed", "ann@example.com"), ("denied", "eve@elsewhere.test")]
