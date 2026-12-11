"""The live verification script, run against the fake RMS so it works before a real check."""

import os
import subprocess
import sys
from collections.abc import Iterator

import pytest

from tests.e2e.helpers import ROOT, fake_rms, stdio_params


@pytest.fixture(scope="module")
def origin() -> Iterator[str]:
    with fake_rms() as url:
        yield url


def _run(origin: str, **extra: str) -> subprocess.CompletedProcess[str]:
    params = stdio_params(RMS_BASE_URL=origin).env or {}
    env = {**os.environ, **params, "RMS_VERIFY_DAY": "2026-03-04", **extra}
    script = ROOT / "scripts" / "verify_live.py"
    return subprocess.run(  # noqa: S603
        [sys.executable, str(script)], env=env, capture_output=True, text=True, check=False
    )


def test_every_tool_passes_against_the_fake(origin: str) -> None:
    done = _run(origin)
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.stdout.count("| pass |") == 16
    assert done.stdout.count("| clean |") == 16
    assert "zq" not in done.stdout


def test_bad_credentials_stop_early_and_fail(origin: str) -> None:
    done = _run(origin, RMS_AGENT_PASSWORD="wrong")
    assert done.returncode == 1
    assert "| `list_properties` | FAIL |" in done.stdout
