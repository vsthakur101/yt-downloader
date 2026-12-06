"""The only module that imports yt_dlp directly.

Every other layer talks to this adapter, never to yt_dlp's API or progress
hooks (dicts with machine-readable keys, not scraped terminal text) directly.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, cast

import yt_dlp

from ytdl.exceptions import DownloadFailedError, ExtractionError


class YtdlpAdapter:
    def __init__(self, extra_opts: dict[str, Any] | None = None) -> None:
        self._extra_opts = extra_opts or {}

    def extract_info(
        self, url: str, download: bool = False, extra_opts: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        opts = {"quiet": True, "no_warnings": True, **self._extra_opts, **(extra_opts or {})}
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=download)
        except yt_dlp.utils.DownloadError as exc:
            raise ExtractionError(str(exc)) from exc
        if info is None:
            raise ExtractionError(f"No information could be extracted for {url}")
        return cast("dict[str, Any]", info)

    def download(
        self,
        url: str,
        format_selector: str,
        output_template: str,
        progress_hook: Callable[[dict[str, Any]], None] | None = None,
        postprocessors: list[dict[str, Any]] | None = None,
        extra_opts: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        opts: dict[str, Any] = {
            "format": format_selector,
            "outtmpl": output_template,
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            "continuedl": True,
            "retries": 5,
            "fragment_retries": 5,
            **self._extra_opts,
        }
        if progress_hook is not None:
            opts["progress_hooks"] = [progress_hook]
        if postprocessors:
            opts["postprocessors"] = postprocessors
        if extra_opts:
            opts.update(extra_opts)
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
        except yt_dlp.utils.DownloadError as exc:
            raise DownloadFailedError(str(exc)) from exc
        if info is None:
            raise DownloadFailedError(f"Download produced no result for {url}")
        return cast("dict[str, Any]", info)

    @staticmethod
    def clip_range_opts(start: float, end: float, frame_accurate: bool) -> dict[str, Any]:
        """yt-dlp opts for downloading only a time range of a video.

        For sites with fragment-level (HLS/DASH) access this downloads only
        the requested fragments ("fast approximate cut"); force_keyframes_at_cuts
        trims to an exact frame at the cost of a local re-encode.
        """
        return {
            "download_ranges": yt_dlp.utils.download_range_func(None, [(start, end)]),
            "force_keyframes_at_cuts": frame_accurate,
        }
