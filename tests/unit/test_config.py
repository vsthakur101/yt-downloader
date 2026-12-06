from pathlib import Path

import pytest

from ytdl.config.loader import load_config, reset_config, save_config, set_config_value
from ytdl.exceptions import ConfigError
from ytdl.models import Quality


def test_defaults_when_no_file(tmp_path: Path) -> None:
    config = load_config(tmp_path / "missing.toml")
    assert config.general.default_quality == Quality.BEST
    assert config.download.workers == 3


def test_save_and_load_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    config = load_config(path)
    config.general.default_quality = Quality.P1080
    save_config(config, path)

    reloaded = load_config(path)
    assert reloaded.general.default_quality == Quality.P1080


def test_set_config_value_validates() -> None:
    config = load_config(Path("/nonexistent"))
    updated = set_config_value(config, "general.default_quality", "720p")
    assert updated.general.default_quality == Quality.P720


def test_set_config_value_rejects_unknown_key() -> None:
    config = load_config(Path("/nonexistent"))
    with pytest.raises(ConfigError):
        set_config_value(config, "general.not_a_real_field", "x")


def test_set_config_value_rejects_unknown_section() -> None:
    config = load_config(Path("/nonexistent"))
    with pytest.raises(ConfigError):
        set_config_value(config, "nope.field", "x")


def test_set_config_value_rejects_invalid_value() -> None:
    config = load_config(Path("/nonexistent"))
    with pytest.raises(ConfigError):
        set_config_value(config, "general.default_quality", "not-a-quality")


def test_reset_restores_defaults(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    config = load_config(path)
    config.download.workers = 10
    save_config(config, path)

    reset_config(path)
    assert load_config(path).download.workers == 3


def test_malformed_file_raises(tmp_path: Path) -> None:
    path = tmp_path / "bad.toml"
    path.write_text("[section\nkey = ")
    with pytest.raises(ConfigError):
        load_config(path)
