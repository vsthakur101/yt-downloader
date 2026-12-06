"""Built-in and user-defined download profiles (reusable presets).

User profiles live in the config file's [profiles.<name>] table; built-ins
are not persisted and cannot be overwritten or deleted.
"""

from __future__ import annotations

from ytdl.config.models import AppConfig
from ytdl.exceptions import ConfigError

BUILTIN_PROFILES: dict[str, dict[str, str]] = {
    "mobile": {"quality": "480p", "format": "mp4"},
    "standard": {"quality": "720p", "format": "mp4"},
    "hd": {"quality": "1080p", "format": "mp4"},
    "ultra": {"quality": "2160p", "format": "mp4"},
    "maximum": {"quality": "best", "format": "mp4"},
    "music": {"audio_format": "mp3", "bitrate": "320k"},
    "podcast": {"audio_format": "mp3", "bitrate": "128k"},
    "storage-saver": {"quality": "360p", "format": "mp4"},
    "study": {"quality": "720p", "format": "mp4", "subtitles": "true"},
    "archive": {"quality": "best", "format": "mkv", "subtitles": "true"},
}


def list_profiles(config: AppConfig) -> dict[str, dict[str, str]]:
    return {**BUILTIN_PROFILES, **config.profiles}


def get_profile(config: AppConfig, name: str) -> dict[str, str]:
    profiles = list_profiles(config)
    if name not in profiles:
        raise ConfigError(f"Unknown profile: {name}")
    return profiles[name]


def create_profile(config: AppConfig, name: str, settings: dict[str, str]) -> AppConfig:
    if name in BUILTIN_PROFILES:
        raise ConfigError(f"Cannot overwrite built-in profile: {name}")
    updated = config.model_copy(deep=True)
    updated.profiles[name] = settings
    return updated


def update_profile(config: AppConfig, name: str, settings: dict[str, str]) -> AppConfig:
    if name in BUILTIN_PROFILES:
        raise ConfigError(f"Cannot modify built-in profile: {name}")
    if name not in config.profiles:
        raise ConfigError(f"Unknown profile: {name}")
    updated = config.model_copy(deep=True)
    updated.profiles[name] = {**updated.profiles[name], **settings}
    return updated


def delete_profile(config: AppConfig, name: str) -> AppConfig:
    if name in BUILTIN_PROFILES:
        raise ConfigError(f"Cannot delete built-in profile: {name}")
    if name not in config.profiles:
        raise ConfigError(f"Unknown profile: {name}")
    updated = config.model_copy(deep=True)
    del updated.profiles[name]
    return updated
