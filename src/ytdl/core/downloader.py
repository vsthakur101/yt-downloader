"""Core download orchestration: builds yt-dlp options from domain requests
and turns yt-dlp's result dicts back into domain models."""

from __future__ import annotations

import glob as glob_module
import tempfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from ytdl.adapters.ytdlp_adapter import YtdlpAdapter
from ytdl.core.format_selector import build_container_format_selector, build_format_selector
from ytdl.core.playlist_manager import parse_items_spec
from ytdl.exceptions import YtdlError
from ytdl.models import Chapter, DownloadResult, Quality, SubtitleTrack, VideoInfo
from ytdl.utils.sanitize import sanitize_filename
from ytdl.utils.vtt import TranscriptSegment, parse_vtt

ProgressHook = Callable[[dict[str, Any]], None]

DEFAULT_OUTPUT_DIR = Path.home() / "Downloads" / "YouTube"
VALID_CONTAINERS = {"mp4", "mkv", "webm", "mov", "avi"}


def _subtitle_tracks_from_raw(raw: dict[str, Any]) -> list[SubtitleTrack]:
    tracks = []
    for lang, formats in (raw.get("subtitles") or {}).items():
        tracks.append(SubtitleTrack(
            language=lang, is_automatic=False,
            formats=sorted({f.get("ext", "") for f in formats}),
        ))
    for lang, formats in (raw.get("automatic_captions") or {}).items():
        tracks.append(SubtitleTrack(
            language=lang, is_automatic=True,
            formats=sorted({f.get("ext", "") for f in formats}),
        ))
    return tracks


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
        categories=raw.get("categories") or [],
        tags=raw.get("tags") or [],
        chapters=[
            Chapter(title=c.get("title", "Untitled"), start_time=c["start_time"],
                    end_time=c["end_time"])
            for c in (raw.get("chapters") or [])
        ],
        subtitles=_subtitle_tracks_from_raw(raw),
        resolution=raw.get("resolution"),
        fps=raw.get("fps"),
        vcodec=raw.get("vcodec") if raw.get("vcodec") != "none" else None,
        acodec=raw.get("acodec") if raw.get("acodec") != "none" else None,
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
        container: str = "mp4",
        output_dir: Path = DEFAULT_OUTPUT_DIR,
        progress_hook: ProgressHook | None = None,
        embed_subtitles: bool = False,
        subtitle_langs: list[str] | None = None,
        embed_metadata: bool = False,
        embed_chapters: bool = False,
        *,
        match_container: bool = False,
    ) -> DownloadResult:
        selector = build_format_selector(quality=quality, format_id=format_id)
        filename = "%(title)s [%(id)s].%(ext)s"
        extra_opts: dict[str, Any] = {"merge_output_format": container}
        postprocessors: list[dict[str, Any]] = []
        if match_container:
            selector = build_container_format_selector(quality, container)
            filename = f"%(title)s [%(id)s] ({quality.value} {container}).%(ext)s"
            postprocessors.append({"key": "FFmpegVideoRemuxer", "preferedformat": container})
        if embed_subtitles:
            extra_opts["writesubtitles"] = True
            extra_opts["writeautomaticsub"] = True
            extra_opts["subtitleslangs"] = subtitle_langs or ["en"]
            postprocessors.append({"key": "FFmpegEmbedSubtitle"})
        if embed_metadata:
            postprocessors.append({"key": "FFmpegMetadata", "add_chapters": embed_chapters})
        raw = self._adapter.download(
            url, selector, str(output_dir / "Videos" / filename), progress_hook=progress_hook,
            postprocessors=postprocessors or None, extra_opts=extra_opts,
        )
        return _result_from_raw(raw, requested_quality=quality.value)

    def download_subtitles(
        self,
        url: str,
        langs: list[str],
        fmt: str = "srt",
        output_dir: Path = DEFAULT_OUTPUT_DIR,
    ) -> list[Path]:
        """Download subtitle files only, preferring manually created tracks."""
        info = self.get_info(url)
        manual_langs = {t.language for t in info.subtitles if not t.is_automatic}
        outtmpl = str(output_dir / "Subtitles" / "%(title)s [%(id)s].%(ext)s")
        self._adapter.download(
            url, "bv*+ba/b", outtmpl,
            extra_opts={
                "skip_download": True,
                "writesubtitles": True,
                "writeautomaticsub": not manual_langs.issuperset(langs),
                "subtitleslangs": langs,
                "subtitlesformat": fmt,
            },
        )
        base = output_dir / "Subtitles"
        pattern = f"*{glob_module.escape(f'[{info.id}]')}*.{glob_module.escape(fmt)}"
        return sorted(base.glob(pattern))

    def get_transcript(self, url: str, lang: str = "en") -> list[TranscriptSegment]:
        """Extract a transcript without downloading the video or keeping a
        subtitle file around: fetches the VTT track to a temp dir and parses it."""
        with tempfile.TemporaryDirectory() as tmp:
            paths = self.download_subtitles(url, langs=[lang], fmt="vtt", output_dir=Path(tmp))
            if not paths:
                return []
            return parse_vtt(paths[0].read_text())

    def download_thumbnail(
        self, url: str, fmt: str = "jpg", output_dir: Path = DEFAULT_OUTPUT_DIR,
    ) -> Path | None:
        outtmpl = str(output_dir / "Thumbnails" / "%(title)s [%(id)s].%(ext)s")
        info = self.get_info(url)
        self._adapter.download(
            url, "bv*+ba/b", outtmpl,
            extra_opts={"skip_download": True, "writethumbnail": True},
            # yt-dlp only runs 'post_process'-stage postprocessors on an actual
            # download; skip_download=True needs 'before_dl' to run at all.
            postprocessors=[
                {"key": "FFmpegThumbnailsConvertor", "format": fmt, "when": "before_dl"},
            ],
        )
        base = output_dir / "Thumbnails"
        pattern = f"*{glob_module.escape(f'[{info.id}]')}*.{glob_module.escape(fmt)}"
        matches = sorted(base.glob(pattern))
        return matches[0] if matches else None

    def download_clip(
        self,
        url: str,
        start: float,
        end: float,
        quality: Quality = Quality.BEST,
        frame_accurate: bool = False,
        container: str = "mp4",
        output_dir: Path = DEFAULT_OUTPUT_DIR,
        progress_hook: ProgressHook | None = None,
    ) -> DownloadResult:
        selector = build_format_selector(quality=quality)
        outtmpl = str(output_dir / "Clips" / "%(title)s [%(id)s] (clip).%(ext)s")
        extra_opts = {
            "merge_output_format": container,
            **YtdlpAdapter.clip_range_opts(start, end, frame_accurate),
        }
        raw = self._adapter.download(
            url, selector, outtmpl, progress_hook=progress_hook, extra_opts=extra_opts,
        )
        return _result_from_raw(raw, requested_quality=quality.value)

    def _download_audio_to(
        self,
        url: str,
        outtmpl: str,
        audio_format: str,
        bitrate: str,
        progress_hook: ProgressHook | None,
    ) -> DownloadResult:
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

    def download_audio(
        self,
        url: str,
        audio_format: str = "mp3",
        bitrate: str = "best",
        output_dir: Path = DEFAULT_OUTPUT_DIR,
        progress_hook: ProgressHook | None = None,
    ) -> DownloadResult:
        outtmpl = str(output_dir / "Audio" / "%(title)s [%(id)s].%(ext)s")
        return self._download_audio_to(url, outtmpl, audio_format, bitrate, progress_hook)

    def download_playlist_audio(
        self,
        url: str,
        audio_format: str = "mp3",
        bitrate: str = "best",
        items: str | None = None,
        output_dir: Path = DEFAULT_OUTPUT_DIR,
        workers: int = 1,
        progress_hook: ProgressHook | None = None,
    ) -> list[DownloadResult]:
        """Extract audio from every (or selected) entry of a playlist."""
        flat = self._adapter.extract_info(
            url, download=False, extra_opts={"extract_flat": "in_playlist"},
        )
        entries = [e for e in (flat.get("entries") or []) if e]
        playlist_dir = sanitize_filename(flat.get("title") or "playlist")

        indices: list[int] = list(range(1, len(entries) + 1))
        if items:
            wanted = set(parse_items_spec(items))
            indices = [i for i in indices if i in wanted]

        def _one(index: int) -> DownloadResult:
            entry = entries[index - 1]
            video_url = entry.get("url") or f"https://www.youtube.com/watch?v={entry['id']}"
            filename = f"{index:03d} - %(title)s [%(id)s].%(ext)s"
            outtmpl = str(output_dir / "Playlists" / playlist_dir / filename)
            try:
                return self._download_audio_to(
                    video_url, outtmpl, audio_format, bitrate, progress_hook,
                )
            except YtdlError as exc:
                return DownloadResult(
                    video_id=str(entry.get("id", "")), title=entry.get("title", "Untitled"),
                    output_path=Path(), requested_quality=f"{audio_format}@{bitrate}",
                    success=False, error=str(exc),
                )

        by_position: dict[int, DownloadResult] = {}
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = {pool.submit(_one, idx): pos for pos, idx in enumerate(indices)}
            for future in as_completed(futures):
                by_position[futures[future]] = future.result()
        return [by_position[pos] for pos in range(len(indices))]

    def download_playlist(
        self,
        url: str,
        quality: Quality = Quality.BEST,
        items: str | None = None,
        container: str = "mp4",
        output_dir: Path = DEFAULT_OUTPUT_DIR,
        workers: int = 1,
        progress_hook: ProgressHook | None = None,
        skip_video_ids: set[str] | None = None,
        *,
        match_container: bool = False,
    ) -> list[DownloadResult]:
        """Download playlist entries with a bounded worker pool.

        Each entry is downloaded as an independent video so a failed/unavailable
        one is skipped without aborting the rest, and entries can proceed in
        parallel (unlike yt-dlp's own single-session playlist download, which
        is sequential). `skip_video_ids` lets a caller (e.g. `sync`) exclude
        already-downloaded videos up front.
        """
        flat = self._adapter.extract_info(
            url, download=False, extra_opts={"extract_flat": "in_playlist"},
        )
        entries = [e for e in (flat.get("entries") or []) if e]
        playlist_dir = sanitize_filename(flat.get("title") or "playlist")
        selector = build_format_selector(quality=quality)
        variant = ""
        postprocessors = None
        if match_container:
            selector = build_container_format_selector(quality, container)
            variant = f" ({quality.value} {container})"
            postprocessors = [{"key": "FFmpegVideoRemuxer", "preferedformat": container}]

        indices: list[int] = list(range(1, len(entries) + 1))
        if items:
            wanted = set(parse_items_spec(items))
            indices = [i for i in indices if i in wanted]
        if skip_video_ids:
            indices = [i for i in indices if str(entries[i - 1].get("id")) not in skip_video_ids]

        def _download_one(index: int) -> DownloadResult:
            entry = entries[index - 1]
            video_url = entry.get("url") or f"https://www.youtube.com/watch?v={entry['id']}"
            filename = f"{index:03d} - %(title)s [%(id)s]{variant}.%(ext)s"
            outtmpl = str(output_dir / "Playlists" / playlist_dir / filename)
            try:
                raw = self._adapter.download(
                    video_url, selector, outtmpl, progress_hook=progress_hook,
                    postprocessors=postprocessors,
                    extra_opts={"merge_output_format": container},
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
