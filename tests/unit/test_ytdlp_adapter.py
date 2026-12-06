"""Verifies the opts dict YtdlpAdapter builds for yt_dlp, without touching the
network: yt_dlp.YoutubeDL itself is mocked, since this is the one module
allowed to import yt_dlp at all."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest
import yt_dlp

from ytdl.adapters.ytdlp_adapter import YtdlpAdapter, _with_disk_space_check
from ytdl.exceptions import DownloadFailedError, ExtractionError


def _mock_ydl(info: dict[str, Any] | None) -> MagicMock:
    instance = MagicMock()
    instance.extract_info.return_value = info
    instance.__enter__.return_value = instance
    instance.__exit__.return_value = False
    return instance


@patch("ytdl.adapters.ytdlp_adapter.load_config")
@patch("ytdl.adapters.ytdlp_adapter.yt_dlp.YoutubeDL")
def test_download_uses_configured_retries(
    mock_ydl_cls: MagicMock, mock_load_config: MagicMock,
) -> None:
    mock_load_config.return_value.download.retries = 7
    mock_ydl_cls.return_value = _mock_ydl({"id": "x"})

    YtdlpAdapter().download("https://x", "best", "out.mp4")

    opts = mock_ydl_cls.call_args[0][0]
    assert opts["retries"] == 7
    assert opts["fragment_retries"] == 7


@patch("ytdl.adapters.ytdlp_adapter.load_config")
@patch("ytdl.adapters.ytdlp_adapter.yt_dlp.YoutubeDL")
def test_extra_opts_override_configured_retries(
    mock_ydl_cls: MagicMock, mock_load_config: MagicMock,
) -> None:
    mock_load_config.return_value.download.retries = 7
    mock_ydl_cls.return_value = _mock_ydl({"id": "x"})

    YtdlpAdapter(extra_opts={"retries": 1, "fragment_retries": 1}).download(
        "https://x", "best", "out.mp4",
    )

    opts = mock_ydl_cls.call_args[0][0]
    assert opts["retries"] == 1
    assert opts["fragment_retries"] == 1


@patch("ytdl.adapters.ytdlp_adapter.load_config")
@patch("ytdl.adapters.ytdlp_adapter.yt_dlp.YoutubeDL")
def test_download_wraps_download_error(
    mock_ydl_cls: MagicMock, mock_load_config: MagicMock,
) -> None:
    mock_load_config.return_value.download.retries = 5
    instance = _mock_ydl(None)
    instance.extract_info.side_effect = yt_dlp.utils.DownloadError("boom")
    mock_ydl_cls.return_value = instance

    with pytest.raises(DownloadFailedError):
        YtdlpAdapter().download("https://x", "best", "out.mp4")


@patch("ytdl.adapters.ytdlp_adapter.yt_dlp.YoutubeDL")
def test_extract_info_wraps_download_error(mock_ydl_cls: MagicMock) -> None:
    instance = _mock_ydl(None)
    instance.extract_info.side_effect = yt_dlp.utils.DownloadError("boom")
    mock_ydl_cls.return_value = instance

    with pytest.raises(ExtractionError):
        YtdlpAdapter().extract_info("https://x")


@patch("ytdl.adapters.ytdlp_adapter.yt_dlp.YoutubeDL")
def test_extract_info_raises_on_none_result(mock_ydl_cls: MagicMock) -> None:
    mock_ydl_cls.return_value = _mock_ydl(None)

    with pytest.raises(ExtractionError):
        YtdlpAdapter().extract_info("https://x")


def test_clip_range_opts_sets_force_keyframes() -> None:
    opts = YtdlpAdapter.clip_range_opts(10.0, 20.0, frame_accurate=True)
    assert opts["force_keyframes_at_cuts"] is True
    assert "download_ranges" in opts


def test_disk_space_check_aborts_when_insufficient(tmp_path: Any) -> None:
    hook = _with_disk_space_check(str(tmp_path / "out.mp4"), inner=None)
    huge = 10**18  # far more than any real free disk space

    with pytest.raises(DownloadFailedError, match="Insufficient disk space"):
        hook({"status": "downloading", "total_bytes": huge})


def test_disk_space_check_passes_through_when_sufficient(tmp_path: Any) -> None:
    calls = []
    hook = _with_disk_space_check(str(tmp_path / "out.mp4"), inner=calls.append)

    hook({"status": "downloading", "total_bytes": 1})

    assert len(calls) == 1


def test_disk_space_check_skips_when_size_unknown(tmp_path: Any) -> None:
    calls = []
    hook = _with_disk_space_check(str(tmp_path / "out.mp4"), inner=calls.append)

    hook({"status": "downloading"})  # no total_bytes/total_bytes_estimate at all

    assert len(calls) == 1


def test_disk_space_check_only_runs_once(tmp_path: Any) -> None:
    calls = []
    hook = _with_disk_space_check(str(tmp_path / "out.mp4"), inner=calls.append)

    hook({"status": "downloading", "total_bytes": 1})
    hook({"status": "downloading", "total_bytes": 10**18})  # would abort if re-checked

    assert len(calls) == 2
