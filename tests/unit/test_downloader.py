from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

from ytdl.core.downloader import Downloader
from ytdl.models import Quality


def _fake_adapter(extract_return: dict[str, Any]) -> MagicMock:
    adapter = MagicMock()
    adapter.extract_info.return_value = extract_return
    adapter.download.return_value = extract_return
    return adapter


def test_get_info_maps_fields() -> None:
    adapter = _fake_adapter({
        "id": "abc123",
        "title": "A video",
        "channel": "Some Channel",
        "webpage_url": "https://www.youtube.com/watch?v=abc123",
    })
    info = Downloader(adapter).get_info("https://www.youtube.com/watch?v=abc123")
    assert info.id == "abc123"
    assert info.title == "A video"
    assert info.channel == "Some Channel"
    assert not info.is_playlist


def test_get_info_detects_playlist() -> None:
    adapter = _fake_adapter({
        "id": "PL1", "title": "My Playlist", "_type": "playlist",
        "entries": [{"id": "a"}, {"id": "b"}], "webpage_url": "https://x",
    })
    info = Downloader(adapter).get_info("https://www.youtube.com/playlist?list=PL1")
    assert info.is_playlist
    assert info.playlist_count == 2


def test_download_video_builds_result() -> None:
    adapter = _fake_adapter({
        "id": "abc123", "title": "A video", "height": 720,
        "filepath": "/tmp/out/A video [abc123].mp4", "filesize": 1024,
    })
    result = Downloader(adapter).download_video(
        "https://www.youtube.com/watch?v=abc123", quality=Quality.P720,
    )
    assert result.success
    assert result.output_path == Path("/tmp/out/A video [abc123].mp4")
    assert result.actual_resolution == "720p"
    adapter.download.assert_called_once()
    _, kwargs = adapter.download.call_args
    assert "height<=720" in adapter.download.call_args.args[1]


def test_download_audio_forces_extension() -> None:
    adapter = _fake_adapter({
        "id": "abc123", "title": "A song", "filepath": "/tmp/out/A song [abc123].webm",
    })
    result = Downloader(adapter).download_audio(
        "https://www.youtube.com/watch?v=abc123", audio_format="mp3",
    )
    assert result.output_path.suffix == ".mp3"


def test_get_info_maps_categories_tags_chapters_subtitles() -> None:
    adapter = _fake_adapter({
        "id": "abc123", "title": "A video", "webpage_url": "https://x",
        "categories": ["Education"], "tags": ["python", "tutorial"],
        "chapters": [{"title": "Intro", "start_time": 0.0, "end_time": 10.0}],
        "subtitles": {"en": [{"ext": "vtt"}]},
        "automatic_captions": {"hi": [{"ext": "vtt"}]},
    })
    info = Downloader(adapter).get_info("https://x")
    assert info.categories == ["Education"]
    assert info.tags == ["python", "tutorial"]
    assert info.chapters[0].title == "Intro"
    langs = {t.language: t.is_automatic for t in info.subtitles}
    assert langs == {"en": False, "hi": True}


def test_download_clip_passes_range_opts() -> None:
    adapter = _fake_adapter({"id": "abc123", "title": "A clip"})
    Downloader(adapter).download_clip("https://x", 10.0, 20.0, quality=Quality.BEST)
    _, kwargs = adapter.download.call_args
    assert "download_ranges" in kwargs["extra_opts"]
    assert kwargs["extra_opts"]["force_keyframes_at_cuts"] is False


def test_download_subtitles_prefers_manual(tmp_path: Path) -> None:
    adapter = _fake_adapter({
        "id": "abc123", "title": "A video", "webpage_url": "https://x",
        "subtitles": {"en": [{"ext": "srt"}]},
    })
    Downloader(adapter).download_subtitles(
        "https://x", langs=["en"], fmt="srt", output_dir=tmp_path,
    )
    _, kwargs = adapter.download.call_args
    assert kwargs["extra_opts"]["writeautomaticsub"] is False


def test_download_subtitles_falls_back_to_automatic(tmp_path: Path) -> None:
    adapter = _fake_adapter({
        "id": "abc123", "title": "A video", "webpage_url": "https://x",
        "subtitles": {},
    })
    Downloader(adapter).download_subtitles(
        "https://x", langs=["en"], fmt="srt", output_dir=tmp_path,
    )
    _, kwargs = adapter.download.call_args
    assert kwargs["extra_opts"]["writeautomaticsub"] is True


def test_download_playlist_skips_already_downloaded() -> None:
    adapter = MagicMock()
    adapter.extract_info.return_value = {
        "title": "My Playlist",
        "entries": [{"id": "a", "title": "A"}, {"id": "b", "title": "B"}],
    }
    adapter.download.side_effect = lambda url, *a, **k: {
        "id": "a" if "watch?v=a" in url else "b", "title": "x",
    }
    results = Downloader(adapter).download_playlist(
        "https://x", skip_video_ids={"a"},
    )
    assert len(results) == 1
    assert results[0].video_id == "b"
