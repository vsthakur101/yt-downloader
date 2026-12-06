"""Core download orchestration: builds yt-dlp options from domain requests
and turns yt-dlp's result dicts back into domain models."""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from ytdl.adapters.ytdlp_adapter import YtdlpAdapter
from ytdl.core.format_selector import build_format_selector
from ytdl.core.playlist_manager import parse_items_spec
from ytdl.exceptions import YtdlError
from ytdl.models import DownloadResult, Quality, VideoInfo
from ytdl.utils.sanitize import sanitize_filename

ProgressHook = Callable[[dict[str, Any]], None]

DEFAULT_OUTPUT_DIR = Path.home() / "Downloads" / "YouTube"


def _video_info_from_raw(raw: dict[str, Any]) -> VideoInfo:
    is_playlist = raw.get("_type") == "playlist" or "entries" in raw
    return VideoInfo(
        id=str(raw.get("id", "")),
        title=raw.get("title", "Untitled"),
        channel=raw.get("channel") or raw.get("uploader"),
        channel_id=raw.get("channel_id"),
        duration=raw.get("duration"),
        upload_date=raw.get("upload_date"),
        view_count=raw.get("view_count"),
        description=raw.get("description"),
        thumbnail=raw.get("thumbnail"),
        webpage_url=raw.get("webpage_url", raw.get("original_url", "")),
        is_playlist=is_playlist,
        playlist_count=raw.get("playlist_count") or (
            len(raw["entries"]) if isinstance(raw.get("entries"), list) else None
        ),
    )


def _result_from_raw(raw: dict[str, Any], requested_quality: str) -> DownloadResult:
    filepath = raw.get("filepath")
    if not filepath and raw.get("requested_downloads"):
        filepath = raw["requested_downloads"][0].get("filepath")
    height = raw.get("height")
    return DownloadResult(
        video_id=str(raw.get("id", "")),
        title=raw.get("title", "Untitled"),
        output_path=Path(filepath) if filepath else Path(),
        requested_quality=requested_quality,
        actual_resolution=f"{height}p" if height else None,
        file_size=raw.get("filesize") or raw.get("filesize_approx"),
        success=True,
    )


class Downloader:
    def __init__(self, adapter: YtdlpAdapter | None = None) -> None:
        self._adapter = adapter or YtdlpAdapter()

    def get_info(self, url: str) -> VideoInfo:
        raw = self._adapter.extract_info(url, download=False)
        return _video_info_from_raw(raw)

    def download_video(
        self,
        url: str,
        quality: Quality = Quality.BEST,
        format_id: str | None = None,
        output_dir: Path = DEFAULT_OUTPUT_DIR,
        progress_hook: ProgressHook | None = None,
    ) -> DownloadResult:
        selector = build_format_selector(quality=quality, format_id=format_id)
        outtmpl = str(output_dir / "Videos" / "%(title)s [%(id)s].%(ext)s")
        raw = self._adapter.download(
            url, selector, outtmpl, progress_hook=progress_hook,
            extra_opts={"merge_output_format": "mp4"},
        )
        return _result_from_raw(raw, requested_quality=quality.value)

    def download_audio(
        self,
        url: str,
        audio_format: str = "mp3",
        bitrate: str = "best",
        output_dir: Path = DEFAULT_OUTPUT_DIR,
        progress_hook: ProgressHook | None = None,
    ) -> DownloadResult:
        outtmpl = str(output_dir / "Audio" / "%(title)s [%(id)s].%(ext)s")
        postprocessor: dict[str, Any] = {
            "key": "FFmpegExtractAudio",
            "preferredcodec": audio_format,
        }
        if bitrate != "best":
            postprocessor["preferredquality"] = bitrate.rstrip("k")
        raw = self._adapter.download(
            url,
            "ba/b",
            outtmpl,
            progress_hook=progress_hook,
            postprocessors=[
                postprocessor,
                {"key": "FFmpegMetadata"},
                {"key": "EmbedThumbnail"},
            ],
            extra_opts={"writethumbnail": True},
        )
        result = _result_from_raw(raw, requested_quality=f"{audio_format}@{bitrate}")
        result.output_path = result.output_path.with_suffix(f".{audio_format}")
        return result

    def download_playlist(
        self,
        url: str,
        quality: Quality = Quality.BEST,
        items: str | None = None,
        output_dir: Path = DEFAULT_OUTPUT_DIR,
        workers: int = 1,
        progress_hook: ProgressHook | None = None,
    ) -> list[DownloadResult]:
        """Download playlist entries with a bounded worker pool.

        Each entry is downloaded as an independent video so a failed/unavailable
        one is skipped without aborting the rest, and entries can proceed in
        parallel (unlike yt-dlp's own single-session playlist download, which
        is sequential).
        """
        flat = self._adapter.extract_info(
            url, download=False, extra_opts={"extract_flat": "in_playlist"},
        )
        entries = [e for e in (flat.get("entries") or []) if e]
        playlist_dir = sanitize_filename(flat.get("title") or "playlist")
        selector = build_format_selector(quality=quality)

        indices: list[int] = list(range(1, len(entries) + 1))
        if items:
            wanted = set(parse_items_spec(items))
            indices = [i for i in indices if i in wanted]

        def _download_one(index: int) -> DownloadResult:
            entry = entries[index - 1]
            video_url = entry.get("url") or f"https://www.youtube.com/watch?v={entry['id']}"
            filename = f"{index:03d} - %(title)s [%(id)s].%(ext)s"
            outtmpl = str(output_dir / "Playlists" / playlist_dir / filename)
            try:
                raw = self._adapter.download(
                    video_url, selector, outtmpl, progress_hook=progress_hook,
                    extra_opts={"merge_output_format": "mp4"},
                )
                return _result_from_raw(raw, requested_quality=quality.value)
            except YtdlError as exc:
                return DownloadResult(
                    video_id=str(entry.get("id", "")), title=entry.get("title", "Untitled"),
                    output_path=Path(), requested_quality=quality.value,
                    success=False, error=str(exc),
                )

        by_position: dict[int, DownloadResult] = {}
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = {pool.submit(_download_one, idx): pos for pos, idx in enumerate(indices)}
            for future in as_completed(futures):
                by_position[futures[future]] = future.result()
        return [by_position[pos] for pos in range(len(indices))]
