"""Command line behaviour (the server run itself is covered by e2e)."""

from unittest.mock import MagicMock

import pytest

from rms_mcp import cli


def test_defaults_to_stdio_on_localhost() -> None:
    args = cli.parse_args([])
    assert (args.http, args.host, args.port) == (False, "127.0.0.1", 8000)


def test_prints_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        cli.parse_args(["--version"])
    assert capsys.readouterr().out.startswith("rms-mcp ")


@pytest.mark.parametrize(("argv", "expected"), [([], ()), (["--http", "--port", "9"], ("streamable-http",))])
def test_runs_chosen_transport(monkeypatch: pytest.MonkeyPatch, argv: list[str], expected: tuple[str]) -> None:
    server = MagicMock()
    monkeypatch.setattr(cli, "build_server", lambda: server)
    cli.main(argv)
    assert server.run.call_args.args == expected


def test_warns_when_exposed(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(cli, "build_server", MagicMock)
    cli.main(["--http", "--host", "0.0.0.0"])  # noqa: S104
    assert "no authentication" in capsys.readouterr().err
