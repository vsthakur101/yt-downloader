"""Pydantic config schema. Unknown keys and invalid values are rejected
(extra="forbid") so `config set`/a hand-edited file fails with a clear error
instead of silently being ignored."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict

from ytdl.models import Quality

DEFAULT_OUTPUT_DIR = Path.home() / "Downloads" / "YouTube"


class _Section(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


class GeneralConfig(_Section):
    output_directory: Path = DEFAULT_OUTPUT_DIR
    default_quality: Quality = Quality.BEST
    default_format: str = "mp4"
    interactive: bool = True


class DownloadConfig(_Section):
    workers: int = 3
    fragment_workers: int = 4
    retries: int = 5
    resume: bool = True
    skip_existing: bool = True
    bandwidth_limit: str = ""


class AudioConfig(_Section):
    format: str = "mp3"
    bitrate: str = "320k"
    embed_thumbnail: bool = True


class SubtitlesConfig(_Section):
    enabled: bool = False
    languages: list[str] = ["en"]
    format: str = "srt"
    embed: bool = False


class MetadataConfig(_Section):
    enabled: bool = True
    save_json: bool = False
    embed_chapters: bool = True


class LoggingConfig(_Section):
    level: str = "INFO"
    save_to_file: bool = True


class PrivacyConfig(_Section):
    telemetry: bool = False


class AppConfig(_Section):
    general: GeneralConfig = GeneralConfig()
    download: DownloadConfig = DownloadConfig()
    audio: AudioConfig = AudioConfig()
    subtitles: SubtitlesConfig = SubtitlesConfig()
    metadata: MetadataConfig = MetadataConfig()
    logging: LoggingConfig = LoggingConfig()
    privacy: PrivacyConfig = PrivacyConfig()
    profiles: dict[str, dict[str, str]] = {}
