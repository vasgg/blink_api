from __future__ import annotations

from dataclasses import dataclass
import os


def _env_bool(name: str, *, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class Settings:
    api_token: str
    enable_docs: bool
    blink1_tool_path: str
    command_timeout_s: float
    events_maxlen: int
    dry_run: bool


def load_settings() -> Settings:
    api_token = os.getenv("BLINK_API_TOKEN", "").strip()
    if not api_token:
        raise RuntimeError("BLINK_API_TOKEN is required")

    blink1_tool_path = os.getenv("BLINK1_TOOL_PATH", "blink1-tool").strip() or "blink1-tool"

    try:
        command_timeout_s = float(os.getenv("BLINK_COMMAND_TIMEOUT_S", "2.0"))
    except ValueError as exc:
        raise RuntimeError("BLINK_COMMAND_TIMEOUT_S must be a number") from exc

    try:
        events_maxlen = int(os.getenv("BLINK_EVENTS_MAXLEN", "200"))
    except ValueError as exc:
        raise RuntimeError("BLINK_EVENTS_MAXLEN must be an integer") from exc

    return Settings(
        api_token=api_token,
        enable_docs=_env_bool("BLINK_ENABLE_DOCS", default=False),
        blink1_tool_path=blink1_tool_path,
        command_timeout_s=command_timeout_s,
        events_maxlen=max(1, events_maxlen),
        dry_run=_env_bool("BLINK_DRY_RUN", default=False),
    )

