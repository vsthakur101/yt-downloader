import pytest

from ytdl.core.url_utils import (
    extract_video_id,
    is_playlist_url,
    is_valid_youtube_url,
    normalize_url,
)


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://youtu.be/dQw4w9WgXcQ",
        "https://www.youtube.com/shorts/dQw4w9WgXcQ",
        "https://music.youtube.com/watch?v=dQw4w9WgXcQ",
    ],
)
def test_valid_urls(url: str) -> None:
    assert is_valid_youtube_url(url)


@pytest.mark.parametrize(
    "url",
    ["https://evil.com/watch?v=dQw4w9WgXcQ", "not a url", "ftp://youtube.com/watch?v=x"],
)
def test_invalid_urls(url: str) -> None:
    assert not is_valid_youtube_url(url)


def test_normalize_youtu_be() -> None:
    assert normalize_url("https://youtu.be/dQw4w9WgXcQ") == (
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    )


def test_normalize_rejects_invalid() -> None:
    with pytest.raises(ValueError):
        normalize_url("https://evil.com/watch?v=x")


def test_is_playlist_url() -> None:
    assert is_playlist_url("https://www.youtube.com/playlist?list=PLabc")
    assert is_playlist_url("https://www.youtube.com/watch?v=x&list=PLabc")
    assert not is_playlist_url("https://www.youtube.com/watch?v=x")


def test_extract_video_id() -> None:
    assert extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert extract_video_id("https://youtu.be/dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert extract_video_id("https://www.youtube.com/shorts/dQw4w9WgXcQ") == "dQw4w9WgXcQ"
