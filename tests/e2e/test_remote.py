"""End to end: ``rms-mcp --remote`` as a real HTTP server, with fake RMS and fake OIDC provider."""

import json
import os
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import httpx2
import pytest

from tests.e2e.helpers import fake_rms, free_port, serve, stdio_params
from tests.e2e.oauth import call_tool, result_text, sign_in, tokens
from tests.fake_oidc import CLIENT_ID, CLIENT_SECRET
from tests.fake_rms import NAME_MARKER, PII_MARKER

ALLOWED, DENIED = "ann@example.com", "eve@elsewhere.example"
WEEK = {"dates": "arrive", "from_date": "2026-03-01", "to_date": "2026-03-08", "property_ids": [1]}


@dataclass
class Stack:
    """The running servers and where the remote server's stdout (the audit log) goes."""

    public: str
    idp: str
    log: Path

    def audit(self) -> list[dict[str, object]]:
        """Audit lines written so far."""
        lines = self.log.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.startswith("{") and '"audit"' in line]


def _remote_env(rms: str, idp: str, public: str) -> dict[str, str]:
    oidc = {"OIDC_ISSUER": idp, "OIDC_CLIENT_ID": CLIENT_ID, "OIDC_CLIENT_SECRET": CLIENT_SECRET}
    access = {"PUBLIC_URL": public, "SEAL_KEY": "a" * 43 + "=", "ALLOWED_EMAILS": ALLOWED}
    return {**os.environ, **stdio_params(RMS_BASE_URL=rms).env, **oidc, **access}  # type: ignore[dict-item]


@pytest.fixture(scope="module")
def stack() -> Iterator[Stack]:
    idp_port, mcp_port = free_port(), free_port()
    with tempfile.TemporaryDirectory() as tmp, fake_rms() as rms:
        log = Path(tmp) / "stdout.log"
        with serve(["tests.fake_oidc", str(idp_port)], idp_port) as idp, log.open("wb") as out:
            env = _remote_env(rms, idp, f"http://127.0.0.1:{mcp_port}")
            args = ["rms_mcp", "--remote", "--port", str(mcp_port)]
            with serve(args, mcp_port, env=env, stdout=out) as public:
                yield Stack(public, idp, log)


def _signed_in(stack: Stack, http: httpx2.Client, email: str) -> dict[str, str]:
    http.post(f"{stack.idp}/_fake/next", json={"email": email})
    return sign_in(http, stack.public)


def test_allowed_user_calls_tools_and_is_audited(stack: Stack) -> None:
    with httpx2.Client(follow_redirects=False, timeout=30) as http:
        token = tokens(http, stack.public, _signed_in(stack, http, ALLOWED))["access_token"]
        reply = call_tool(http, stack.public, token, "search_reservations", WEEK)
    assert reply.status_code == 200, reply.text
    text = result_text(reply)
    assert "1001" in text
    assert PII_MARKER not in text
    assert NAME_MARKER not in text
    calls = [a for a in stack.audit() if a["audit"] == "tool_call" and a["user"] == ALLOWED]
    assert calls[-1]["tool"] == "search_reservations"
    assert "1001" not in json.dumps(calls[-1]), "the audit log must not contain results"


def test_email_not_on_the_allowlist_is_turned_away(stack: Stack) -> None:
    with httpx2.Client(follow_redirects=False, timeout=30) as http:
        granted = _signed_in(stack, http, DENIED)
    assert granted.get("error") == "access_denied"
    assert any(
        a["audit"] == "sign_in" and a["user"] == DENIED and a["outcome"] == "denied"
        for a in stack.audit()
    )


@pytest.mark.parametrize("token", ["", "not-a-token"])
def test_mcp_endpoint_needs_a_valid_token(stack: Stack, token: str) -> None:
    with httpx2.Client(timeout=30) as http:
        assert call_tool(http, stack.public, token, "list_properties", {}).status_code == 401
