from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from typer.core import TyperGroup
from typer.main import get_command

from ytdl.cli import interactive, interactive_commands
from ytdl.cli.app import app
from ytdl.cli.commands import clip as clip_cmd
from ytdl.models import DownloadResult, Quality


def test_command_menu_covers_all_public_commands() -> None:
    root = get_command(app)
    assert isinstance(root, TyperGroup)
    shown = {name for options in interactive_commands.COMMAND_MENUS.values()
             for name in options.values()}
    assert shown == {name for name, command in root.commands.items() if not command.hidden}


def _select_answers(monkeypatch: pytest.MonkeyPatch, answers: list[str]) -> None:
    selection = iter(answers)

    def select(prompt, *, choices, **kwargs):
        picked = next(selection)
        matches = [
            choice if isinstance(choice, str) else choice.value
            for choice in choices
            if (choice if isinstance(choice, str) else choice.title) == picked
        ]
        assert len(matches) == 1, f"{picked!r} was unavailable at {prompt!r}"
        return SimpleNamespace(ask=lambda: matches[0])

    monkeypatch.setattr(interactive_commands.questionary, "select", select)


def test_clip_menu_uses_the_real_command_parser(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    url = "https://www.youtube.com/watch?v=jNQXAC9IVRw"
    output = tmp_path / "my clips"
    downloader = MagicMock()
    downloader.download_clip.return_value = DownloadResult(
        video_id="jNQXAC9IVRw", title="Video", output_path=output / "clip.mp4",
        requested_quality="720p", success=True,
    )
    monkeypatch.setattr(clip_cmd, "Downloader", lambda: downloader)
    _select_answers(monkeypatch, [
        "Captions, clips and thumbnails", "Download a time range",
        "Set Quality", "720p", "Set Frame accurate", "Yes",
        "Set Output path", "Run", "Back", "Exit",
    ])
    entries = iter([url, "00:00:02", "00:00:05", str(output)])
    monkeypatch.setattr(interactive_commands.questionary, "text", lambda *a, **kw: (
        SimpleNamespace(ask=lambda: next(entries))
    ))

    with pytest.raises(SystemExit) as exc:
        interactive.run_interactive_menu()

    assert exc.value.code == 0
    args, kwargs = downloader.download_clip.call_args
    assert args == (url, 2.0, 5.0)
    assert kwargs["quality"] == Quality.P720
    assert kwargs["frame_accurate"] is True
    assert kwargs["output_dir"] == output


def test_queue_remove_does_not_run_when_confirmation_is_declined(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _select_answers(monkeypatch, [
        "Queue, history and settings", "Download queue", "Remove", "Run",
        "Back", "Back", "Back", "Exit",
    ])
    monkeypatch.setattr(interactive_commands.questionary, "text", lambda *a, **kw: (
        SimpleNamespace(ask=lambda: "42")
    ))
    confirm = MagicMock(return_value=SimpleNamespace(ask=lambda: False))
    monkeypatch.setattr(interactive_commands.questionary, "confirm", confirm)
    run_command = MagicMock()
    monkeypatch.setattr(interactive_commands, "_run_command", run_command)

    with pytest.raises(SystemExit):
        interactive.run_interactive_menu()

    confirm.assert_called_once_with("Remove this job from the queue?", default=False)
    run_command.assert_not_called()
