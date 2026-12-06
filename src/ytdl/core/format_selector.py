"""Translate a requested Quality/format-id into a yt-dlp format selector string.

yt-dlp's own selector syntax (bv*/ba/b with filters) already implements quality
fallback, stream merging and "don't upscale" semantics, so we just build the
selector string rather than reimplementing format-ranking logic.
"""

from __future__ import annotations

from ytdl.models import Quality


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
