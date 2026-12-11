"""Settings come from RMS_* variables and refuse bad values."""

import pytest

from rms_mcp.config import REGIONS, ConfigError, load_settings

BASE = {
    "RMS_CLIENT_ID": "7",
    "RMS_CLIENT_PASSWORD": "cp",
    "RMS_AGENT_ID": "9",
    "RMS_AGENT_PASSWORD": "ap",
}


def test_defaults() -> None:
    s = load_settings(BASE)
    assert (s.client_id, s.agent_id, s.module_type, s.region_url) == (
        7,
        9,
        "datawarehouse",
        REGIONS["au"],
    )
    assert (s.base_url, s.guest_names, s.training, s.max_records) == (None, False, False, 5000)


def test_options() -> None:
    env = BASE | {
        "RMS_REGION": "EU",
        "RMS_BASE_URL": "https://h.test/",
        "RMS_SHOW_GUEST_NAME": "true",
    }
    env |= {
        "RMS_USE_TRAINING_DATABASE": "yes",
        "RMS_MAX_RECORDS": "50",
        "RMS_INSTRUCTIONS_FILE": "n.md",
    }
    s = load_settings(env)
    assert (s.region_url, s.base_url, s.guest_names, s.training) == (
        REGIONS["eu"],
        "https://h.test",
        True,
        True,
    )
    assert (s.max_records, s.instructions_file) == (50, "n.md")


def test_repr_hides_passwords() -> None:
    assert "cp" not in repr(load_settings(BASE)).replace("client", "")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"RMS_AGENT_PASSWORD": " "}, "RMS_AGENT_PASSWORD not set"),
        ({"RMS_CLIENT_ID": "abc"}, "positive whole number"),
        ({"RMS_REGION": "mars"}, "RMS_REGION"),
        ({"RMS_BASE_URL": "http://h.test"}, "https"),
    ],
)
def test_rejects(change: dict[str, str], message: str) -> None:
    with pytest.raises(ConfigError, match=message):
        load_settings(BASE | change)


def test_local_http_base_allowed_and_env_default(monkeypatch: pytest.MonkeyPatch) -> None:
    for k, v in (BASE | {"RMS_BASE_URL": "http://localhost:9"}).items():
        monkeypatch.setenv(k, v)
    assert load_settings().base_url == "http://localhost:9"
