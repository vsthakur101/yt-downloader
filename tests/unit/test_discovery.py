from unittest.mock import MagicMock

from ytdl.core.discovery import list_channel_videos, search_videos


def _adapter(entries: list[dict[str, object]]) -> MagicMock:
    adapter = MagicMock()
    adapter.extract_info.return_value = {"entries": entries}
    return adapter


def test_search_videos_maps_entries() -> None:
    adapter = _adapter([{"id": "abc", "title": "T", "channel": "C"}])
    results = search_videos("query", limit=5, adapter=adapter)
    assert results[0].id == "abc"
    assert results[0].url == "https://www.youtube.com/watch?v=abc"
    adapter.extract_info.assert_called_once_with("ytsearch5:query", download=False)


def test_channel_videos_appends_videos_tab() -> None:
    adapter = _adapter([{"id": "a", "title": "Episode 1"}])
    list_channel_videos("https://www.youtube.com/@someone", adapter=adapter)
    url_arg = adapter.extract_info.call_args.args[0]
    assert url_arg.endswith("/videos")


def test_channel_videos_shorts_tab() -> None:
    adapter = _adapter([])
    list_channel_videos("https://www.youtube.com/@someone", shorts_only=True, adapter=adapter)
    url_arg = adapter.extract_info.call_args.args[0]
    assert url_arg.endswith("/shorts")


def test_channel_videos_title_match_filter() -> None:
    adapter = _adapter([{"id": "a", "title": "Python Tutorial"}, {"id": "b", "title": "Cooking"}])
    results = list_channel_videos("https://x", title_match="python", adapter=adapter)
    assert len(results) == 1
    assert results[0].title == "Python Tutorial"


def test_channel_videos_exclude_filter() -> None:
    adapter = _adapter([{"id": "a", "title": "Episode 1"}, {"id": "b", "title": "Trailer"}])
    results = list_channel_videos("https://x", exclude_pattern="trailer", adapter=adapter)
    assert len(results) == 1
    assert results[0].title == "Episode 1"


def test_channel_videos_limit() -> None:
    adapter = _adapter([{"id": str(i), "title": f"V{i}"} for i in range(10)])
    results = list_channel_videos("https://x", limit=3, adapter=adapter)
    assert len(results) == 3
