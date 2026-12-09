"""Run the fake RMS as a real HTTP server in a child process, and start the installed server against it."""

import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from mcp import StdioServerParameters

from tests.fake_rms import AGENT_ID, AGENT_PASSWORD, CLIENT_ID, CLIENT_PASSWORD

ROOT = Path(__file__).resolve().parents[2]


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for(port: int) -> None:
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.1)
    msg = f"fake RMS did not start on port {port}"
    raise TimeoutError(msg)


@contextmanager
def fake_rms() -> Iterator[str]:
    """Yield the origin of a fake RMS running on a free local port."""
    port = _free_port()
    proc = subprocess.Popen([sys.executable, "-m", "tests.fake_rms", str(port)], cwd=ROOT)  # noqa: S603
    try:
        _wait_for(port)
        yield f"http://127.0.0.1:{port}"
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def fake_state(origin: str) -> dict[str, Any]:
    """The fake's counters: logins, discovery calls, refused writes and every request."""
    with urllib.request.urlopen(f"{origin}/_fake/state", timeout=5) as reply:  # noqa: S310
        state: dict[str, Any] = json.load(reply)
    return state


def stdio_params(**env: str) -> StdioServerParameters:
    """Start the installed ``rms-mcp`` command with fake credentials plus ``env``."""
    base = {
        "RMS_CLIENT_ID": str(CLIENT_ID),
        "RMS_CLIENT_PASSWORD": CLIENT_PASSWORD,
        "RMS_AGENT_ID": str(AGENT_ID),
        "RMS_AGENT_PASSWORD": AGENT_PASSWORD,
        "PATH": os.environ.get("PATH", ""),
    }
    return StdioServerParameters(command=sys.executable, args=["-m", "rms_mcp"], env=base | env)
