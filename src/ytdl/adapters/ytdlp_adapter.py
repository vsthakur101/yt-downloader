"""The only module that imports yt_dlp directly.

Every other layer talks to this adapter, never to yt_dlp's API or progress
hooks (dicts with machine-readable keys, not scraped terminal text) directly.
"""

from __future__ import annotations

import logging
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

import yt_dlp

from ytdl.config.loader import load_config
from ytdl.core.logging_setup import LOGGER_NAME, redact_url
from ytdl.exceptions import DownloadFailedError, ExtractionError

ProgressHook = Callable[[dict[str, Any]], None]

logger = logging.getLogger(LOGGER_NAME)


def _with_disk_space_check(output_template: str, inner: ProgressHook | None) -> ProgressHook:
    """Wraps a progress hook to abort, on the first byte, if the destination
    volume clearly can't hold the file yt-dlp just reported a size for.
    Best-effort per the spec ("when size information is available"): a
    livestream or a site that never reports total_bytes just skips the check."""
    output_dir = Path(output_template).parent
    checked = False

    def hook(d: dict[str, Any]) -> None:
        nonlocal checked
        if not checked and d.get("status") == "downloading":
            checked = True
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            if total:
                try:
                    free = shutil.disk_usage(output_dir).free
                except OSError:
                    free = None
                if free is not None and free < total:
                    raise DownloadFailedError(
                        f"Insufficient disk space in {output_dir}: "
                        f"{free / 1_048_576:.0f} MiB free, need ~{total / 1_048_576:.0f} MiB",
                    )
        if inner is not None:
            inner(d)

    return hook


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
            logger.warning("extraction failed for %s: %s", redact_url(url), exc)
            raise ExtractionError(str(exc)) from exc
        if info is None:
            logger.warning("extraction returned no info for %s", redact_url(url))
            raise ExtractionError(f"No information could be extracted for {url}")
        logger.debug("extracted info for %s", redact_url(url))
        return cast("dict[str, Any]", info)

    def download(
        self,
        url: str,
        format_selector: str,
        output_template: str,
        progress_hook: ProgressHook | None = None,
        postprocessors: list[dict[str, Any]] | None = None,
        extra_opts: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        configured_retries = load_config().download.retries
        opts: dict[str, Any] = {
            "format": format_selector,
            "outtmpl": output_template,
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            "continuedl": True,
            "retries": configured_retries,
            "fragment_retries": configured_retries,
            **self._extra_opts,
        }
        opts["progress_hooks"] = [_with_disk_space_check(output_template, progress_hook)]
        if postprocessors:
            opts["postprocessors"] = postprocessors
        if extra_opts:
            opts.update(extra_opts)
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
        except yt_dlp.utils.DownloadError as exc:
            logger.error("download failed for %s: %s", redact_url(url), exc)
            raise DownloadFailedError(str(exc)) from exc
        if info is None:
            logger.error("download produced no result for %s", redact_url(url))
            raise DownloadFailedError(f"Download produced no result for {url}")
        logger.info("downloaded %s", redact_url(url))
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
