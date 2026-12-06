"""CLI-level tests via CliRunner. Kept to argument validation, --help/--version,
and other paths that never touch the real user data/config directories, so the
suite stays hermetic (service-level tests already cover DB behavior with
tmp_path-backed connections)."""

from __future__ import annotations

from typer.testing import CliRunner

from ytdl import exit_codes
from ytdl.cli.app import app

runner = CliRunner()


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
