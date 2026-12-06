"""Interactive menu shown when `ytdl` is run with no arguments in a terminal.

Phase 1 scope only: offers the commands actually implemented so far, not the
full menu from the spec (queue/history/stats/settings land in later phases).
"""

from __future__ import annotations

import questionary
from rich.console import Console

from ytdl import exit_codes
from ytdl.core.downloader import DEFAULT_OUTPUT_DIR, Downloader
from ytdl.core.url_utils import is_valid_youtube_url, normalize_url
from ytdl.exceptions import YtdlError
from ytdl.models import Quality
from ytdl.ui.progress import DownloadProgress

console = Console()

_BANNER = r"""
╭─────────────────────────────────────────╮
│               YTDL CLI                   │
│       YouTube Download Manager           │
╰─────────────────────────────────────────╯
"""

_ACTIONS = [
    "Download single video",
    "Download playlist",
    "Extract audio",
    "System diagnostics",
    "Exit",
]


def _ask_url(prompt: str) -> str | None:
    url = questionary.text(prompt).ask()
    if not url:
        return None
    if not is_valid_youtube_url(url):
        console.print("[red]That doesn't look like a YouTube URL.[/red]")
        return None
    return normalize_url(url)


def run_interactive_menu() -> None:
    console.print(_BANNER)
    downloader = Downloader()

    while True:
        choice = questionary.select("What would you like to do?", choices=_ACTIONS).ask()
        if choice is None or choice == "Exit":
            break

        try:
            if choice == "Download single video":
                url = _ask_url("Video URL:")
                if not url:
                    continue
                quality = questionary.select(
                    "Quality:", choices=[q.value for q in Quality],
                ).ask()
                if quality is None:
                    continue
                with DownloadProgress() as progress:
                    result = downloader.download_video(
                        url, quality=Quality(quality), output_dir=DEFAULT_OUTPUT_DIR,
                        progress_hook=progress.hook,
                    )
                console.print(f"[green]Downloaded[/green] {result.title} -> {result.output_path}")

            elif choice == "Download playlist":
                url = _ask_url("Playlist URL:")
                if not url:
                    continue
                with DownloadProgress() as progress:
                    results = downloader.download_playlist(
                        url, output_dir=DEFAULT_OUTPUT_DIR, progress_hook=progress.hook,
                    )
                succeeded = sum(1 for r in results if r.success)
                console.print(f"[green]{succeeded}/{len(results)} items downloaded[/green]")

            elif choice == "Extract audio":
                url = _ask_url("Video URL:")
                if not url:
                    continue
                with DownloadProgress() as progress:
                    result = downloader.download_audio(
                        url, output_dir=DEFAULT_OUTPUT_DIR, progress_hook=progress.hook,
                    )
                console.print(f"[green]Extracted[/green] {result.title} -> {result.output_path}")

            elif choice == "System diagnostics":
                import typer

                from ytdl.cli.commands.doctor import doctor as doctor_cmd

                try:
                    doctor_cmd()
                except typer.Exit:
                    pass

        except YtdlError as exc:
            console.print(f"[red]Error:[/red] {exc}")
        except KeyboardInterrupt:
            console.print("\n[yellow]Cancelled.[/yellow]")
            break

    raise SystemExit(exit_codes.SUCCESS)
