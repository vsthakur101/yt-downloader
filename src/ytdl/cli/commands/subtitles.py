from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from ytdl import exit_codes
from ytdl.config.loader import load_config
from ytdl.core.downloader import Downloader
from ytdl.core.url_utils import is_valid_youtube_url, normalize_url
from ytdl.exceptions import YtdlError

console = Console()
err_console = Console(stderr=True)
_config = load_config()


def subtitles(
    url: str = typer.Argument(...),
    lang: str = typer.Option("en", "--lang", help="Comma-separated language codes"),
    fmt: str = typer.Option("srt", "--format", help="srt|vtt|ass"),
    output: Path = typer.Option(_config.general.output_directory, "--output", "-o"),
) -> None:
    """Download subtitles/captions without downloading the video."""
    if not is_valid_youtube_url(url):
        err_console.print(f"[red]Invalid URL:[/red] {url}")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    langs = [s.strip() for s in lang.split(",") if s.strip()]
    try:
        paths = Downloader().download_subtitles(
            normalize_url(url), langs=langs, fmt=fmt, output_dir=output,
        )
    except YtdlError as exc:
        err_console.print(f"[red]Failed:[/red] {exc}")
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED) from exc

    if not paths:
        err_console.print("[yellow]No subtitles available in the requested language(s).[/yellow]")
        raise typer.Exit(exit_codes.PARTIAL_SUCCESS)
    for path in paths:
        console.print(f"[green]Saved[/green] {path}")
