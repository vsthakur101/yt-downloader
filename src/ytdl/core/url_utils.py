"""YouTube URL validation and normalization."""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse

_ALLOWED_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
}

_VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def is_valid_youtube_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    host = parsed.netloc.lower()
    return host in _ALLOWED_HOSTS


def normalize_url(url: str) -> str:
    """Return a canonical https:// form of a YouTube URL."""
    url = url.strip()
    if not is_valid_youtube_url(url):
        raise ValueError(f"Not a valid YouTube URL: {url}")
    parsed = urlparse(url)
    if parsed.netloc.lower() == "youtu.be":
        video_id = parsed.path.lstrip("/")
        return f"https://www.youtube.com/watch?v={video_id}"
    return url


def is_playlist_url(url: str) -> bool:
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    if "list" in qs:
        return True
    return parsed.path.startswith("/playlist")


def extract_video_id(url: str) -> str | None:
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    if "v" in qs:
        return qs["v"][0]
    if parsed.netloc.lower() == "youtu.be":
        candidate = parsed.path.lstrip("/")
        return candidate or None
    if "/shorts/" in parsed.path:
        candidate = parsed.path.split("/shorts/")[-1].strip("/")
        return candidate or None
    return None
