"""CLI-level tests via CliRunner. Kept to argument validation, --help/--version,
and other paths that never touch the real user data/config directories, so the
suite stays hermetic (service-level tests already cover DB behavior with
tmp_path-backed connections)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from ytdl import exit_codes
from ytdl.cli.app import app
from ytdl.cli.commands import audio as audio_cmd
from ytdl.cli.commands import download as download_cmd
from ytdl.cli.commands import history_cmd, profile_cmd, queue_cmd
from ytdl.cli.commands import stats as stats_cmd
from ytdl.config.loader import load_config as _real_load_config
from ytdl.config.loader import save_config as _real_save_config
from ytdl.models import DownloadResult
from ytdl.services.history_service import HistoryService
from ytdl.services.queue_service import QueueService

runner = CliRunner()


class _FakeDownloader:
    """Stands in for core.downloader.Downloader so these tests never touch yt-dlp."""

    def __init__(self, *_a: object, **_k: object) -> None:
        self.calls = 0
        self.last_kwargs: dict[str, object] = {}

    def download_video(self, url: str, **kwargs: object) -> DownloadResult:
        self.calls += 1
        self.last_kwargs = kwargs
        return DownloadResult(
            video_id="jNQXAC9IVRw", title="Me at the zoo", output_path=Path("/tmp/out.mp4"),
            requested_quality="best", actual_resolution="144p", success=True,
        )

    def download_audio(self, url: str, **kwargs: object) -> DownloadResult:
        self.calls += 1
        self.last_kwargs = kwargs
        return DownloadResult(
            video_id="jNQXAC9IVRw", title="Me at the zoo", output_path=Path("/tmp/out.mp3"),
            requested_quality="mp3@320k", success=True,
        )


def test_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "ytdl" in result.stdout


def test_help() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "download" in result.stdout


def test_download_rejects_invalid_url() -> None:
    # Single invalid URL -> all URLs failed -> DOWNLOAD_FAILED, matching
    # download.py's "skip invalid, count as failure" behavior.
    result = runner.invoke(app, ["download", "not-a-url"])
    assert result.exit_code == exit_codes.DOWNLOAD_FAILED


def test_download_alias_rejects_invalid_url_too() -> None:
    result = runner.invoke(app, ["dl", "not-a-url"])
    assert result.exit_code == exit_codes.DOWNLOAD_FAILED


def test_download_rejects_bad_limit_rate() -> None:
    result = runner.invoke(
        app, ["download", "https://www.youtube.com/watch?v=jNQXAC9IVRw", "--limit-rate", "fast"],
    )
    assert result.exit_code == exit_codes.INVALID_INPUT
    assert "Invalid rate limit" in result.output


def test_info_rejects_invalid_url() -> None:
    result = runner.invoke(app, ["info", "not-a-url"])
    assert result.exit_code == exit_codes.INVALID_INPUT


def test_playlist_rejects_invalid_url() -> None:
    result = runner.invoke(app, ["playlist", "not-a-url"])
    assert result.exit_code == exit_codes.INVALID_INPUT


def test_subtitles_rejects_invalid_url() -> None:
    result = runner.invoke(app, ["subtitles", "not-a-url"])
    assert result.exit_code == exit_codes.INVALID_INPUT


def test_thumbnail_rejects_invalid_url() -> None:
    result = runner.invoke(app, ["thumbnail", "not-a-url"])
    assert result.exit_code == exit_codes.INVALID_INPUT


def test_transcript_rejects_invalid_url() -> None:
    result = runner.invoke(app, ["transcript", "not-a-url"])
    assert result.exit_code == exit_codes.INVALID_INPUT


def test_sync_rejects_invalid_url() -> None:
    result = runner.invoke(app, ["sync", "not-a-url"])
    assert result.exit_code == exit_codes.INVALID_INPUT


def test_clip_rejects_invalid_url() -> None:
    result = runner.invoke(
        app, ["clip", "not-a-url", "--start", "00:00:01", "--end", "00:00:02"],
    )
    assert result.exit_code == exit_codes.INVALID_INPUT


def test_clip_rejects_bad_timestamp() -> None:
    result = runner.invoke(
        app,
        [
            "clip", "https://www.youtube.com/watch?v=jNQXAC9IVRw",
            "--start", "not-a-time", "--end", "00:00:02",
        ],
    )
    assert result.exit_code == exit_codes.INVALID_INPUT


def test_audio_rejects_invalid_url() -> None:
    result = runner.invoke(app, ["audio", "not-a-url"])
    assert result.exit_code == exit_codes.INVALID_INPUT


def test_audio_rejects_unsupported_format() -> None:
    result = runner.invoke(
        app,
        ["audio", "https://www.youtube.com/watch?v=jNQXAC9IVRw", "--format", "exe"],
    )
    assert result.exit_code == exit_codes.INVALID_INPUT


def test_batch_rejects_missing_file() -> None:
    result = runner.invoke(app, ["batch", "/no/such/file.txt"])
    assert result.exit_code != 0


def test_search_rejects_invalid_limit_rate_combo_is_not_applicable() -> None:
    # search has no --limit-rate; sanity check it still validates query presence.
    result = runner.invoke(app, ["search"])
    assert result.exit_code != 0


def test_update_check_reports_version_and_command() -> None:
    result = runner.invoke(app, ["update", "--check"])
    assert result.exit_code == 0
    assert "ytdl" in result.stdout
    assert "To update" in result.stdout


def test_doctor_runs() -> None:
    result = runner.invoke(app, ["doctor"])
    assert "Diagnostics" in result.stdout


def test_doctor_alias() -> None:
    result = runner.invoke(app, ["doc"])
    assert "Diagnostics" in result.stdout


_ME_AT_THE_ZOO = "https://www.youtube.com/watch?v=jNQXAC9IVRw"


def test_download_skips_known_duplicate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_path = tmp_path / "history.db"
    history = HistoryService(db_path)
    history.record_result(
        DownloadResult(
            video_id="jNQXAC9IVRw", title="Me at the zoo", output_path=Path("/tmp/out.mp4"),
            requested_quality="best", success=True,
        ),
        _ME_AT_THE_ZOO, output_format="mp4",
    )
    monkeypatch.setattr(download_cmd, "HistoryService", lambda: HistoryService(db_path))
    fake = _FakeDownloader()
    monkeypatch.setattr(download_cmd, "Downloader", lambda *a, **k: fake)

    result = runner.invoke(app, ["download", _ME_AT_THE_ZOO, "--quality", "best"])

    assert result.exit_code == 0
    assert "Skipping" in result.stdout
    assert fake.calls == 0


def test_download_force_bypasses_duplicate_skip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_path = tmp_path / "history.db"
    history = HistoryService(db_path)
    history.record_result(
        DownloadResult(
            video_id="jNQXAC9IVRw", title="Me at the zoo", output_path=Path("/tmp/out.mp4"),
            requested_quality="best", success=True,
        ),
        _ME_AT_THE_ZOO, output_format="mp4",
    )
    monkeypatch.setattr(download_cmd, "HistoryService", lambda: HistoryService(db_path))
    fake = _FakeDownloader()
    monkeypatch.setattr(download_cmd, "Downloader", lambda *a, **k: fake)

    result = runner.invoke(app, ["download", _ME_AT_THE_ZOO, "--quality", "best", "--force"])

    assert result.exit_code == 0
    assert fake.calls == 1


def test_audio_skips_known_duplicate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_path = tmp_path / "history.db"
    history = HistoryService(db_path)
    history.record_result(
        DownloadResult(
            video_id="jNQXAC9IVRw", title="Me at the zoo", output_path=Path("/tmp/out.mp3"),
            requested_quality="mp3@320k", success=True,
        ),
        _ME_AT_THE_ZOO, output_format="mp3",
    )
    monkeypatch.setattr(audio_cmd, "HistoryService", lambda: HistoryService(db_path))
    fake = _FakeDownloader()
    monkeypatch.setattr(audio_cmd, "Downloader", lambda *a, **k: fake)

    result = runner.invoke(app, ["audio", _ME_AT_THE_ZOO])

    assert result.exit_code == 0
    assert "Skipping" in result.stdout
    assert fake.calls == 0


def test_json_mode_stats_emits_valid_structured_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_path = tmp_path / "history.db"
    monkeypatch.setattr(stats_cmd, "HistoryService", lambda: HistoryService(db_path))

    result = runner.invoke(app, ["--json", "stats"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data == {"total": 0, "completed": None, "failed": None, "total_bytes": 0}


def test_json_mode_history_list_emits_json_array(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_path = tmp_path / "history.db"
    history = HistoryService(db_path)
    history.record_result(
        DownloadResult(
            video_id="x", title="A video", output_path=Path("/tmp/x.mp4"),
            requested_quality="720p", success=True,
        ),
        "https://x", output_format="mp4",
    )
    monkeypatch.setattr(history_cmd, "HistoryService", lambda: HistoryService(db_path))

    result = runner.invoke(app, ["--json", "history", "list"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert isinstance(data, list)
    assert data[0]["video_id"] == "x"
    assert data[0]["title"] == "A video"


def test_json_mode_queue_list_emits_json_array(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_path = tmp_path / "queue.db"
    queue = QueueService(db_path)
    queue.add("https://www.youtube.com/watch?v=jNQXAC9IVRw")
    monkeypatch.setattr(queue_cmd, "QueueService", lambda: QueueService(db_path))

    result = runner.invoke(app, ["--json", "queue", "list"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert isinstance(data, list)
    assert data[0]["url"] == "https://www.youtube.com/watch?v=jNQXAC9IVRw"


def test_clean_previews_without_confirm(tmp_path: Path) -> None:
    (tmp_path / "video.mp4.part").write_bytes(b"x")

    result = runner.invoke(app, ["clean", "--output", str(tmp_path)])

    assert result.exit_code == 0
    assert "Dry run" in result.stdout
    assert (tmp_path / "video.mp4.part").exists()


def test_clean_confirm_deletes(tmp_path: Path) -> None:
    (tmp_path / "video.mp4.part").write_bytes(b"x")

    result = runner.invoke(app, ["clean", "--output", str(tmp_path), "--confirm"])

    assert result.exit_code == 0
    assert "Deleted 1/1" in result.stdout
    assert not (tmp_path / "video.mp4.part").exists()


def test_history_restore_rejects_missing_file(tmp_path: Path) -> None:
    result = runner.invoke(
        app, ["history", "restore", str(tmp_path / "no-such-backup.db"), "--confirm"],
    )
    assert result.exit_code == exit_codes.INVALID_INPUT


def test_history_restore_without_confirm_is_a_dry_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    backup_file = tmp_path / "backup.db"
    backup_file.write_bytes(b"x")
    calls: list[object] = []
    monkeypatch.setattr(history_cmd, "restore_database", lambda *a, **k: calls.append(a))

    result = runner.invoke(app, ["history", "restore", str(backup_file)])

    assert result.exit_code == 0
    assert "Dry run" in result.stdout
    assert calls == []  # restore_database must never be called without --confirm


def test_history_backup_calls_backup_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[object] = []
    monkeypatch.setattr(history_cmd, "backup_database", lambda *a, **k: calls.append(a))

    result = runner.invoke(app, ["history", "backup", str(tmp_path / "out.db")])

    assert result.exit_code == 0
    assert len(calls) == 1


def test_clean_dry_run_overrides_confirm(tmp_path: Path) -> None:
    (tmp_path / "video.mp4.part").write_bytes(b"x")

    result = runner.invoke(
        app, ["clean", "--output", str(tmp_path), "--confirm", "--dry-run"],
    )

    assert result.exit_code == 0
    assert "Dry run" in result.stdout
    assert (tmp_path / "video.mp4.part").exists()


def test_download_rejects_bad_container_format(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _FakeDownloader()
    monkeypatch.setattr(download_cmd, "Downloader", lambda *a, **k: fake)

    result = runner.invoke(
        app, ["download", _ME_AT_THE_ZOO, "--format", "exe"],
    )

    assert result.exit_code == exit_codes.INVALID_INPUT
    assert fake.calls == 0


def test_download_applies_profile_quality_and_format(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(download_cmd, "HistoryService", lambda: HistoryService(tmp_path / "h.db"))
    fake = _FakeDownloader()
    monkeypatch.setattr(download_cmd, "Downloader", lambda *a, **k: fake)

    result = runner.invoke(app, ["download", _ME_AT_THE_ZOO, "--profile", "archive"])

    assert result.exit_code == 0
    assert fake.calls == 1
    assert fake.last_kwargs["container"] == "mkv"


def test_download_cli_flag_overrides_profile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(download_cmd, "HistoryService", lambda: HistoryService(tmp_path / "h.db"))
    fake = _FakeDownloader()
    monkeypatch.setattr(download_cmd, "Downloader", lambda *a, **k: fake)

    result = runner.invoke(
        app, ["download", _ME_AT_THE_ZOO, "--profile", "archive", "--format", "webm"],
    )

    assert result.exit_code == 0
    assert fake.last_kwargs["container"] == "webm"


def test_download_unknown_profile_errors() -> None:
    result = runner.invoke(app, ["download", _ME_AT_THE_ZOO, "--profile", "does-not-exist"])

    assert result.exit_code == exit_codes.INVALID_INPUT
    assert "Unknown profile" in result.output


def test_audio_applies_profile_format_and_bitrate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(audio_cmd, "HistoryService", lambda: HistoryService(tmp_path / "h.db"))
    fake = _FakeDownloader()
    monkeypatch.setattr(audio_cmd, "Downloader", lambda *a, **k: fake)

    result = runner.invoke(app, ["audio", _ME_AT_THE_ZOO, "--profile", "podcast"])

    assert result.exit_code == 0
    assert fake.last_kwargs["audio_format"] == "mp3"
    assert fake.last_kwargs["bitrate"] == "128k"


def _patch_profile_config(monkeypatch: pytest.MonkeyPatch, config_file: Path) -> None:
    """profile_cmd reads/writes via the real CONFIG_FILE by default; redirect
    both to a tmp_path-backed file so these tests never touch the user's own
    config, matching the hermetic-test rule used elsewhere in this file."""
    monkeypatch.setattr(profile_cmd, "load_config", lambda: _real_load_config(config_file))
    monkeypatch.setattr(
        profile_cmd, "save_config", lambda cfg: _real_save_config(cfg, config_file),
    )


def test_profile_update_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_profile_config(monkeypatch, tmp_path / "config.toml")
    result = runner.invoke(app, ["profile", "create", "temp-cli", "--quality", "480p"])
    assert result.exit_code == 0

    result = runner.invoke(app, ["profile", "update", "temp-cli", "--quality", "720p"])
    assert result.exit_code == 0
    assert "Updated profile" in result.stdout


def test_profile_update_unknown_profile_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_profile_config(monkeypatch, tmp_path / "config.toml")
    result = runner.invoke(app, ["profile", "update", "does-not-exist", "--quality", "720p"])
    assert result.exit_code == exit_codes.INVALID_INPUT


def test_profile_export_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_profile_config(monkeypatch, tmp_path / "config.toml")
    output = tmp_path / "mobile.json"
    result = runner.invoke(app, ["profile", "export", "mobile", "--output", str(output)])

    assert result.exit_code == 0
    assert json.loads(output.read_text()) == {"mobile": {"quality": "480p", "format": "mp4"}}
