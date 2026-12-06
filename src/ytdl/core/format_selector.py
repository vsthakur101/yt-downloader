"""Translate a requested Quality/format-id into a yt-dlp format selector string.

yt-dlp's own selector syntax (bv*/ba/b with filters) already implements quality
fallback, stream merging and "don't upscale" semantics, so we just build the
selector string rather than reimplementing format-ranking logic.
"""

from __future__ import annotations

from typing import Any

from ytdl.models import Quality

_CONTAINER_EXTENSIONS = {
    "mp4": ({"mp4"}, {"m4a", "mp4"}),
    "webm": ({"webm"}, {"webm"}),
    "mkv": (set(), set()),
}


def available_video_heights(formats: list[dict[str, Any]]) -> dict[str, set[int]]:
    """Find output containers and source heights that can include both video and audio."""
    available: dict[str, set[int]] = {}
    for container, (video_exts, audio_exts) in _CONTAINER_EXTENSIONS.items():
        has_separate_audio = any(
            f.get("vcodec") == "none" and f.get("acodec") not in (None, "none")
            and (not audio_exts or f.get("ext") in audio_exts)
            for f in formats
        )
        videos = [
            f for f in formats if f.get("vcodec") not in (None, "none")
            and (not video_exts or f.get("ext") in video_exts)
            and (has_separate_audio or f.get("acodec") not in (None, "none"))
        ]
        if videos:
            available[container] = {f["height"] for f in videos if f.get("height")}
    return available


def build_container_format_selector(quality: Quality, container: str) -> str:
    video_exts, audio_exts = _CONTAINER_EXTENSIONS[container]
    video = f"[ext={next(iter(video_exts))}]" if video_exts else ""
    audio = f"[ext~='^({'|'.join(sorted(audio_exts))})$']" if audio_exts else ""
    height = f"[height<={quality.height}]" if quality.height else ""
    return f"bv*{video}{height}+ba{audio}/b{video}{height}"


def build_format_selector(
    quality: Quality | None = None,
    format_id: str | None = None,
    max_height: int | None = None,
) -> str:
    """Return a yt-dlp ``-f`` selector string.

    Precedence: explicit custom format_id > quality > max_height > best.
    """
    if format_id:
        return format_id

    if quality is None or quality == Quality.BEST:
        height = max_height
        if height:
            return f"bv*[height<={height}]+ba/b[height<={height}]/bv*+ba/b"
        return "bv*+ba/b"

    if quality == Quality.WORST:
        return "wv*+wa/w"

    height = quality.height
    if height is None:
        return "bv*+ba/b"
    # Never upscale: cap at the requested height, fall back to the best
    # available streams at or below it, and finally to anything at all.
    return f"bv*[height<={height}]+ba[height<={height}]/b[height<={height}]/bv*+ba/b"
