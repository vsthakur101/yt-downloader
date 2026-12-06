from pathlib import Path

import pytest

from ytdl.config.loader import load_config
from ytdl.config.profiles import create_profile, delete_profile, list_profiles, update_profile
from ytdl.exceptions import ConfigError


def _config():
    return load_config(Path("/nonexistent"))


def test_builtin_profiles_present() -> None:
    profiles = list_profiles(_config())
    assert "mobile" in profiles
    assert "music" in profiles


def test_create_and_list_user_profile() -> None:
    config = _config()
    updated = create_profile(config, "my-profile", {"quality": "720p"})
    assert "my-profile" in list_profiles(updated)


def test_cannot_overwrite_builtin() -> None:
    with pytest.raises(ConfigError):
        create_profile(_config(), "mobile", {"quality": "144p"})


def test_delete_user_profile() -> None:
    config = create_profile(_config(), "temp", {"quality": "480p"})
    updated = delete_profile(config, "temp")
    assert "temp" not in list_profiles(updated)


def test_cannot_delete_builtin() -> None:
    with pytest.raises(ConfigError):
        delete_profile(_config(), "mobile")


def test_delete_unknown_profile_raises() -> None:
    with pytest.raises(ConfigError):
        delete_profile(_config(), "does-not-exist")


def test_update_user_profile_merges_settings() -> None:
    config = create_profile(_config(), "temp", {"quality": "480p"})
    updated = update_profile(config, "temp", {"quality": "720p", "audio_format": "mp3"})
    profile = list_profiles(updated)["temp"]
    assert profile == {"quality": "720p", "audio_format": "mp3"}


def test_cannot_update_builtin_profile() -> None:
    with pytest.raises(ConfigError):
        update_profile(_config(), "mobile", {"quality": "144p"})


def test_cannot_update_unknown_profile() -> None:
    with pytest.raises(ConfigError):
        update_profile(_config(), "does-not-exist", {"quality": "144p"})
