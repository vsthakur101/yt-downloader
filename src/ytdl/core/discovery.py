"""Search YouTube and list/filter a channel's uploads (flat extraction, no
per-video metadata fetch, so results come back quickly)."""

from __future__ import annotations

import re
from typing import Any

from ytdl.adapters.ytdlp_adapter import YtdlpAdapter
from ytdl.models import SearchResult


def _entry_to_result(entry: dict[str, Any]) -> SearchResult:
    video_id = entry.get("id", "")
    return SearchResult(
        id=video_id,
        title=entry.get("title", "Untitled"),
        url=entry.get("url") or f"https://www.youtube.com/watch?v={video_id}",
        channel=entry.get("channel") or entry.get("uploader"),
        duration=entry.get("duration"),
        upload_date=entry.get("upload_date"),
        view_count=entry.get("view_count"),
    )


def search_videos(
    query: str, limit: int = 10, adapter: YtdlpAdapter | None = None,
) -> list[SearchResult]:
    adapter = adapter or YtdlpAdapter()
    raw = adapter.extract_info(f"ytsearch{limit}:{query}", download=False)
    return [_entry_to_result(e) for e in (raw.get("entries") or []) if e]


def list_channel_videos(
    channel_url: str,
    limit: int | None = None,
    shorts_only: bool = False,
    title_match: str | None = None,
    exclude_pattern: str | None = None,
    adapter: YtdlpAdapter | None = None,
) -> list[SearchResult]:
    adapter = adapter or YtdlpAdapter()
    base = channel_url.rstrip("/")
    tab = "/shorts" if shorts_only else "/videos"
    if not base.endswith(("/videos", "/shorts")):
        base += tab
    extra_opts: dict[str, Any] = {"extract_flat": "in_playlist"}
    if limit:
        extra_opts["playlistend"] = limit
    raw = adapter.extract_info(base, download=False, extra_opts=extra_opts)
    entries = [_entry_to_result(e) for e in (raw.get("entries") or []) if e]

    if title_match:
        pattern = re.compile(title_match, re.IGNORECASE)
        entries = [e for e in entries if pattern.search(e.title)]
    if exclude_pattern:
        exclude = re.compile(exclude_pattern, re.IGNORECASE)
        entries = [e for e in entries if not exclude.search(e.title)]
    if limit:
        entries = entries[:limit]
    return entries
