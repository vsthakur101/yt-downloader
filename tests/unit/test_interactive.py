from pathlib import Path
from unittest.mock import MagicMock

import pytest

from ytdl.cli import interactive
from ytdl.config.models import AppConfig
from ytdl.exceptions import ExtractionError
from ytdl.models import Quality

_PLAYLIST_URL = "https://www.youtube.com/playlist?list=PLexample"
_VIDEO_URLS = [f"https://www.youtube.com/watch?v=video{i}" for i in range(1, 4)]


def test_playlist_menu_previews_formats_and_downloads_selected_quality(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    config = AppConfig()
    config.general.output_directory = tmp_path
    adapter = MagicMock()
    history = MagicMock()
    answers = iter(["Download a playlist", "mp4", Quality.P720, "Exit"])
    selected_choices = {}

    def select(prompt, *, choices, **kwargs):
        selected_choices[prompt] = choices
        return MagicMock(ask=MagicMock(return_value=next(answers)))

    def prompt_url(prompt, *, validate, **kwargs):
        assert validate("https://example.com") == "Enter a YouTube URL."
        assert validate(_VIDEO_URLS[0]) == "Enter a YouTube playlist URL with a list ID."
        url = " https://www.youtube.com/watch?v=video1&list=PLexample "
        assert validate(url) is True
        return MagicMock(ask=MagicMock(return_value=url))

    def extract(url, **kwargs):
        if url == _PLAYLIST_URL:
            return {"title": "Course", "entries": [{"url": video} for video in _VIDEO_URLS]}
        if url == _VIDEO_URLS[2]:
            raise ExtractionError("Video unavailable")
        heights = [480, 720] if url == _VIDEO_URLS[0] else [480]
        return {"formats": [
            {"ext": "mp4", "vcodec": "avc1", "acodec": "aac", "height": height}
            for height in heights
        ]}

    def download(url, selector, template, **kwargs):
        if url == _VIDEO_URLS[2]:
            raise ExtractionError("Video unavailable")
        assert "height<=720" in selector
        assert "height<=720]/bv" not in selector
        assert kwargs["extra_opts"]["merge_output_format"] == "mp4"
        assert str(tmp_path / "Playlists" / "Course") in template
        assert "(720p mp4)" in template
        return {"title": "Lesson", "filepath": str(tmp_path / "Playlists/Course/lesson.mp4")}

    adapter.extract_info.side_effect = extract
    adapter.download.side_effect = download
    monkeypatch.setattr(interactive.questionary, "select", select)
    monkeypatch.setattr(interactive.questionary, "text", prompt_url)
    monkeypatch.setattr(interactive, "load_config", lambda: config)
    monkeypatch.setattr(interactive, "YtdlpAdapter", lambda **kwargs: adapter)
    monkeypatch.setattr(interactive, "HistoryService", lambda: history)

    with pytest.raises(SystemExit) as exc:
        interactive.run_interactive_menu()
    assert exc.value.code == 0
    assert [choice.value for choice in selected_choices["Save video as"]] == ["mp4", "mkv"]
    assert [choice.title for choice in selected_choices["Video quality"]] == [
        "Best available", "Up to 720p (1/2 videos offer 720p)", "480p",
    ]
    assert adapter.download.call_count == 3
    assert history.record_result.call_count == 2
    output = capsys.readouterr().out
    assert "Found formats for 2 of 3 videos" in output
    assert "2/3 items downloaded" in output


def test_cancel_at_video_format_returns_to_menu_without_downloading(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    answers = iter(["Download a single video", None, "Exit"])
    adapter = MagicMock()
    adapter.extract_info.return_value = {
        "title": "Video",
        "formats": [{"ext": "webm", "vcodec": "vp9", "acodec": "opus", "height": 720}],
    }
    monkeypatch.setattr(interactive.questionary, "select", lambda *a, **kw: MagicMock(
        ask=MagicMock(return_value=next(answers)),
    ))
    monkeypatch.setattr(interactive.questionary, "text", lambda *a, **kw: MagicMock(
        ask=MagicMock(return_value="https://youtu.be/jNQXAC9IVRw?list=PLexample"),
    ))
    monkeypatch.setattr(interactive, "YtdlpAdapter", lambda **kwargs: adapter)

    with pytest.raises(SystemExit):
        interactive.run_interactive_menu()
    adapter.extract_info.assert_called_once_with(
        "https://www.youtube.com/watch?v=jNQXAC9IVRw",
        download=False,
        extra_opts={"noplaylist": True},
    )
    adapter.download.assert_not_called()
