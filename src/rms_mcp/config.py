"""Settings read from the environment. Anything business-specific lives here."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from urllib.parse import urlsplit

REGIONS = {
    "au": "https://restapi12.rmscloud.com",
    "us": "https://restapi13.rmscloud.com",
    "eu": "https://restapi14.rmscloud.com",
    "cn": "https://restapi9.rmscloud.cn",
}
REQUIRED = ("RMS_CLIENT_ID", "RMS_CLIENT_PASSWORD", "RMS_AGENT_ID", "RMS_AGENT_PASSWORD")
TRUE = {"1", "true", "yes", "on"}
ISSUED_BY = "The RMS customer issues these with the REST API agent credentials."


class ConfigError(Exception):
    """Raised when required settings are missing or invalid."""


@dataclass(frozen=True, slots=True)
class Settings:
    """One organisation's RMS credential plus operator choices."""

    client_id: int
    client_password: str
    agent_id: int
    agent_password: str
    region_url: str = REGIONS["au"]
    base_url: str | None = None
    module_type: str = "datawarehouse"
    training: bool = False
    guest_names: bool = False
    max_records: int = 5000
    instructions_file: str | None = None

    def __repr__(self) -> str:
        """Hide passwords so they never land in logs."""
        return (
            f"Settings(client_id={self.client_id}, agent_id={self.agent_id}, "
            f"base_url={self.base_url!r})"
        )


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Build settings from ``RMS_*`` environment variables (see docs/setup.md)."""
    values = os.environ if env is None else env
    if missing := [name for name in REQUIRED if not values.get(name, "").strip()]:
        msg = f"{', '.join(missing)} not set. {ISSUED_BY}"
        raise ConfigError(msg)
    return Settings(
        client_id=_int(values, "RMS_CLIENT_ID"),
        client_password=values["RMS_CLIENT_PASSWORD"],
        agent_id=_int(values, "RMS_AGENT_ID"),
        agent_password=values["RMS_AGENT_PASSWORD"],
        region_url=_region(values.get("RMS_REGION", "au")),
        base_url=_url(values.get("RMS_BASE_URL", "")),
        module_type=values.get("RMS_MODULE_TYPE", "").strip() or "datawarehouse",
        training=values.get("RMS_USE_TRAINING_DATABASE", "").strip().lower() in TRUE,
        guest_names=values.get("RMS_SHOW_GUEST_NAME", "").strip().lower() in TRUE,
        max_records=_int(values, "RMS_MAX_RECORDS", 5000),
        instructions_file=values.get("RMS_INSTRUCTIONS_FILE", "").strip() or None,
    )


def _int(values: Mapping[str, str], name: str, default: int | None = None) -> int:
    raw = values.get(name, "").strip()
    if not raw and default is not None:
        return default
    if not raw.isdigit() or int(raw) < 1:
        msg = f"{name} must be a positive whole number"
        raise ConfigError(msg)
    return int(raw)


def _region(name: str) -> str:
    key = name.strip().lower()
    if key not in REGIONS:
        msg = f"RMS_REGION must be one of {', '.join(REGIONS)}"
        raise ConfigError(msg)
    return REGIONS[key]


def _url(raw: str) -> str | None:
    url = raw.strip().rstrip("/")
    if not url:
        return None
    parts = urlsplit(url)
    if parts.scheme != "https" and parts.hostname not in {"localhost", "127.0.0.1"}:
        msg = "RMS_BASE_URL must use https"
        raise ConfigError(msg)
    return url
