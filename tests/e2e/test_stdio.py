"""End to end: the installed ``rms-mcp`` command over stdio."""

import subprocess
import sys

import pytest
from mcp import Client, StdioServerParameters


@pytest.mark.anyio
async def test_stdio_server_initializes() -> None:
    params = StdioServerParameters(command=sys.executable, args=["-m", "rms_mcp"])
    async with Client(params) as client:
        assert "RMS Cloud" in (client.instructions or "")


def test_installed_command_reports_version() -> None:
    done = subprocess.run(["rms-mcp", "--version"], capture_output=True, text=True, check=True)  # noqa: S607
    assert done.stdout.startswith("rms-mcp ")
