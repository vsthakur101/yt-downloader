"""Browse and run the registered CLI commands from the interactive menu."""

from __future__ import annotations

from collections.abc import Sequence
from typing import cast

import questionary
from rich.console import Console
from typer.core import TyperArgument, TyperCommand, TyperGroup, TyperOption
from typer.main import get_command

from ytdl.core.downloader import VALID_CONTAINERS
from ytdl.models import JobStatus, MediaKind, Quality

console = Console()

COMMAND_MENUS = {
    "Captions, clips and thumbnails": {
        "Download subtitles": "subtitles",
        "Get a transcript": "transcript",
        "Save a thumbnail": "thumbnail",
        "Download a time range": "clip",
    },
    "Search and inspect YouTube": {
        "Search YouTube": "search",
        "Inspect a video": "info",
        "List a video's formats": "formats",
        "Browse or download channel uploads": "channel",
    },
    "Batch, sync and advanced downloads": {
        "Download from a list of URLs": "batch",
        "Sync new videos from a playlist": "sync",
        "Download videos with advanced options": "download",
        "Download a playlist with advanced options": "playlist",
        "Extract audio with advanced options": "audio",
    },
    "Queue, history and settings": {
        "Download queue": "queue",
        "Download history": "history",
        "Download statistics": "stats",
        "Settings": "config",
        "Download profiles": "profile",
    },
    "Maintenance": {
        "System diagnostics": "doctor",
        "Show version and update instructions": "update",
        "Preview or clean temporary downloads": "clean",
    },
}

_FIELD_CHOICES = {
    "quality": [quality.value for quality in Quality],
    "status": [status.value for status in JobStatus],
    "kind": [kind.value for kind in MediaKind],
    "container": sorted(VALID_CONTAINERS),
}
_FORMAT_CHOICES = {
    "subtitles": ["srt", "vtt", "ass"],
    "thumbnail": ["jpg", "png", "webp"],
    "history export": ["csv", "json"],
}
AUDIO_FORMAT_CHOICES = ["mp3", "m4a", "aac", "opus", "flac", "wav"]
_CONFIRM_RUN = {
    "config reset": "Reset saved settings?",
    "profile delete": "Delete this download profile?",
    "queue remove": "Remove this job from the queue?",
}

Field = TyperArgument | TyperOption


def _field_label(field: Field) -> str:
    key = field.name or field.opts[0]
    if key in ("url", "urls"):
        return field.help or ("YouTube URL" if key == "url" else "YouTube video URLs")
    return {
        "fmt": "Format",
        "start": "Start time",
        "end": "End time",
        "output": "Output path",
    }.get(key, key.replace("_", " ").capitalize())


def _ask_field(field: Field, path: str, current: str = "") -> str | None:
    label = _field_label(field)
    values = _FIELD_CHOICES.get(field.name or "")
    if field.name == "fmt":
        values = _FORMAT_CHOICES.get(path)
    elif field.name == "audio_format":
        values = AUDIO_FORMAT_CHOICES
    if isinstance(field, TyperOption) and field.is_flag:
        answer = questionary.select(
            field.help or label,
            choices=[
                questionary.Choice("Yes", value=field.opts[0]),
                questionary.Choice("No", value=""),
            ],
            default=field.opts[0] if current else "",
        ).ask()
        return cast(str | None, answer)
    if values:
        choices = [questionary.Choice(value, value=value) for value in values]
        if not field.required:
            choices.insert(0, questionary.Choice("Use the command default", value=""))
        answer = questionary.select(
            label, choices=choices, default=current or choices[0].value,
        ).ask()
        return cast(str | None, answer)

    if field.nargs == -1:
        hint = "Separate URLs with spaces"
    else:
        hint = field.help if field.help and field.help != label else ""
    instructions = [hint] if hint else []
    if not field.required:
        instructions.append("Blank uses the command default")
    instructions.append("Ctrl+C to go back")
    answer = questionary.text(
        label,
        default=current,
        instruction=f"({'. '.join(instructions)})",
        validate=lambda value: (
            True if value.strip() or not field.required else "Enter a value to continue."
        ),
    ).ask()
    return cast(str | None, answer)


def _run_command(command: TyperCommand, path: str, args: Sequence[str]) -> None:
    try:
        command.main(args=args, prog_name=f"ytdl {path}")
    except SystemExit:
        # Typer already displayed help or the command's error. Keep the menu open.
        pass


def _command_form(
    command: TyperCommand, path: str, defaults: dict[str, str] | None = None,
) -> None:
    console.print(f"ytdl {path}", style="bold", markup=False)
    if command.help:
        console.print(command.help, markup=False)
    if path == "channel":
        console.print("Turn off List only in the options to download channel uploads.")

    fields = [
        p for p in command.params
        if isinstance(p, (TyperArgument, TyperOption)) and not getattr(p, "hidden", False)
    ]
    values = dict(defaults or {})
    for field in fields:
        if field.required:
            option = field.opts[0]
            value = _ask_field(field, path)
            if value is None:
                return
            values[option] = value

    while True:
        choices = [
            questionary.Choice("Run", value="run"),
            *[
                questionary.Choice(
                    f"Set {_field_label(field)}" + (" (set)" if values.get(field.opts[0]) else ""),
                    value=field,
                    description=field.help or "",
                )
                for field in fields if not field.required
            ],
            questionary.Choice("Show command help", value="help"),
            questionary.Choice("Back", value="back"),
        ]
        choice = questionary.select(f"ytdl {path}", choices=choices).ask()
        if choice in (None, "back"):
            return
        if choice == "help":
            _run_command(command, path, ["--help"])
            continue
        if choice == "run":
            confirmation = _CONFIRM_RUN.get(path)
            if values.get("--confirm"):
                if path == "clean" and not values.get("--dry-run"):
                    confirmation = "Delete the temporary files found in the selected folder?"
                elif path == "history restore":
                    confirmation = "Replace the live history and queue with this backup?"
            if confirmation and not questionary.confirm(confirmation, default=False).ask():
                continue
            options: list[str] = []
            arguments: list[str] = []
            for field in fields:
                option = field.opts[0]
                value = values.get(option, "")
                if not value:
                    continue
                if isinstance(field, TyperArgument):
                    arguments.extend(value.split() if field.nargs == -1 else [value])
                elif field.is_flag:
                    options.append(option)
                else:
                    options.append(f"{option}={value}")
            _run_command(command, path, [*options, *(["--", *arguments] if arguments else [])])
            return

        option = choice.opts[0]
        value = _ask_field(choice, path, current=values.get(option, ""))
        if value is not None:
            values[option] = value


def _browse(group: TyperGroup, labels: dict[str, str], title: str, prefix: str = "") -> None:
    choices = [
        questionary.Choice(
            label, value=(label, name), description=group.commands[name].get_short_help_str(),
        )
        for label, name in labels.items() if name in group.commands
    ]
    choices.append(questionary.Choice("Back", value="back"))
    while True:
        answer = questionary.select(title, choices=choices).ask()
        if answer in (None, "back"):
            return
        label, name = answer
        command = group.commands[name]
        path = f"{prefix} {name}".strip()
        if isinstance(command, TyperGroup):
            subcommands = {
                key.replace("-", " ").capitalize(): key
                for key, child in command.commands.items() if not child.hidden
            }
            _browse(command, subcommands, label, prefix=path)
        elif isinstance(command, TyperCommand):
            # The channel command downloads by default. Browsing starts in list mode.
            defaults = {"--list-only": "--list-only"} if name == "channel" else None
            _command_form(command, path, defaults)


def run_command_menu(title: str) -> None:
    from ytdl.cli.app import app

    root = get_command(app)
    if isinstance(root, TyperGroup):
        _browse(root, COMMAND_MENUS[title], title)
