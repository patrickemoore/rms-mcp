"""Command line behaviour (the server run itself is covered by e2e)."""

from pathlib import Path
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


@pytest.mark.parametrize(
    ("argv", "expected"), [([], ()), (["--http", "--port", "9"], ("streamable-http",))]
)
def test_runs_chosen_transport(
    monkeypatch: pytest.MonkeyPatch, argv: list[str], expected: tuple[str]
) -> None:
    server = MagicMock()
    monkeypatch.setattr(cli, "_server", lambda **_: server)
    cli.main(argv)
    assert server.run.call_args.args == expected


def test_warns_when_exposed(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(cli, "_server", MagicMock)
    cli.main(["--http", "--host", "0.0.0.0"])  # noqa: S104
    assert "no authentication" in capsys.readouterr().err


ENV = {
    "RMS_CLIENT_ID": "1",
    "RMS_CLIENT_PASSWORD": "c",
    "RMS_AGENT_ID": "2",
    "RMS_AGENT_PASSWORD": "a",
}


def test_missing_credentials_exit_with_message(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ENV:
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(SystemExit, match=r"RMS_CLIENT_ID.*not set"):
        cli.main([])


def test_builds_server_with_operator_notes(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    notes = tmp_path / "notes.md"
    notes.write_text("Payment mode 31 means the company pays.", encoding="utf-8")
    for name, value in (ENV | {"RMS_INSTRUCTIONS_FILE": str(notes)}).items():
        monkeypatch.setenv(name, value)
    assert "company pays" in (cli._server().instructions or "")
    monkeypatch.setenv("RMS_INSTRUCTIONS_FILE", str(tmp_path / "missing.md"))
    with pytest.raises(SystemExit, match=r"missing\.md"):
        cli.main([])


def test_remote_runs_stateless_http(monkeypatch: pytest.MonkeyPatch) -> None:
    server = MagicMock()
    monkeypatch.setattr(cli, "_server", lambda *, remote: server if remote else None)
    cli.main(["--remote", "--host", "0.0.0.0"])  # noqa: S104
    assert server.run.call_args.args == ("streamable-http",)
    assert server.run.call_args.kwargs["stateless_http"] is True


def test_remote_wraps_the_rms_server_in_sign_in(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in (ENV | REMOTE_ENV).items():
        monkeypatch.setenv(name, value)
    app = cli._server(remote=True).streamable_http_app(stateless_http=True)
    assert "/oauth/callback" in {getattr(route, "path", "") for route in app.routes}


def test_remote_config_error_exits_with_message(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("PUBLIC_URL", raising=False)
    with pytest.raises(SystemExit, match="remote mode needs PUBLIC_URL"):
        cli.main(["--remote"])


REMOTE_ENV = {
    "PUBLIC_URL": "https://mcp.test",
    "OIDC_ISSUER": "https://idp.test",
    "OIDC_CLIENT_ID": "id",
    "OIDC_CLIENT_SECRET": "secret",
    "SEAL_KEY": "a" * 43 + "=",
    "ALLOWED_EMAILS": "ann@example.com",
}
