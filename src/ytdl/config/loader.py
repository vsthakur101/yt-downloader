"""Load/save the TOML config file, with environment-variable overrides.

Precedence (highest first): CLI arguments (resolved by callers) > selected
profile (applied by callers) > environment variables > config file > defaults.
"""

from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any

import platformdirs
import tomli_w
from pydantic import ValidationError

from ytdl.config.models import AppConfig
from ytdl.exceptions import ConfigError

CONFIG_DIR = Path(platformdirs.user_config_dir("ytdl"))
CONFIG_FILE = CONFIG_DIR / "config.toml"

_ENV_OVERRIDES: dict[str, tuple[str, str]] = {
    "YTDL_OUTPUT_DIRECTORY": ("general", "output_directory"),
    "YTDL_DEFAULT_QUALITY": ("general", "default_quality"),
    "YTDL_WORKERS": ("download", "workers"),
    "YTDL_RETRIES": ("download", "retries"),
    "YTDL_AUDIO_FORMAT": ("audio", "format"),
    "YTDL_AUDIO_BITRATE": ("audio", "bitrate"),
}


def _apply_env_overrides(data: dict[str, Any]) -> dict[str, Any]:
    for env_var, (section, field) in _ENV_OVERRIDES.items():
        value = os.environ.get(env_var)
        if value is None:
            continue
        data.setdefault(section, {})[field] = value
    return data


def load_config(path: Path = CONFIG_FILE) -> AppConfig:
    data: dict[str, Any] = {}
    if path.exists():
        try:
            data = tomllib.loads(path.read_text())
        except tomllib.TOMLDecodeError as exc:
            raise ConfigError(f"Malformed config file {path}: {exc}") from exc
    data = _apply_env_overrides(data)
    try:
        return AppConfig.model_validate(data)
    except ValidationError as exc:
        raise ConfigError(f"Invalid configuration: {exc}") from exc


def save_config(config: AppConfig, path: Path = CONFIG_FILE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(tomli_w.dumps(config.model_dump(mode="json")))


def reset_config(path: Path = CONFIG_FILE) -> AppConfig:
    config = AppConfig()
    save_config(config, path)
    return config


def set_config_value(config: AppConfig, dotted_key: str, value: str) -> AppConfig:
    """Set e.g. "general.default_quality" to "1080p", validating the result."""
    if "." not in dotted_key:
        raise ConfigError(f"Key must be of the form <section>.<field>, got: {dotted_key}")
    section, field = dotted_key.split(".", 1)
    data = config.model_dump(mode="json")
    if section not in data or not isinstance(data[section], dict):
        raise ConfigError(f"Unknown config section: {section}")
    if field not in data[section]:
        raise ConfigError(f"Unknown config key: {dotted_key}")
    data[section][field] = value
    try:
        return AppConfig.model_validate(data)
    except ValidationError as exc:
        raise ConfigError(f"Invalid value for {dotted_key}: {exc}") from exc
