"""End to end: the installed ``rms-mcp`` command over stdio."""

import os
import subprocess
import sys

import pytest
from mcp import Client, StdioServerParameters


@pytest.mark.anyio
async def test_stdio_server_initializes() -> None:
    env = dict(os.environ) | {
        "RMS_CLIENT_ID": "1",
        "RMS_CLIENT_PASSWORD": "c",
        "RMS_AGENT_ID": "2",
        "RMS_AGENT_PASSWORD": "a",
    }
    params = StdioServerParameters(command=sys.executable, args=["-m", "rms_mcp"], env=env)
    async with Client(params) as client:
        assert "RMS Cloud" in (client.instructions or "")


def test_installed_command_reports_version() -> None:
    done = subprocess.run(["rms-mcp", "--version"], capture_output=True, text=True, check=True)  # noqa: S607
    assert done.stdout.startswith("rms-mcp ")
