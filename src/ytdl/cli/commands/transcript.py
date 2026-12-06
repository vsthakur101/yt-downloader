from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from ytdl import exit_codes
from ytdl.core.downloader import Downloader
from ytdl.core.url_utils import is_valid_youtube_url, normalize_url
from ytdl.exceptions import YtdlError
from ytdl.utils.vtt import transcript_to_text

console = Console()
err_console = Console(stderr=True)


def transcript(
    url: str = typer.Argument(...),
    lang: str = typer.Option("en", "--lang"),
    timestamps: bool = typer.Option(False, "--timestamps", help="Include [Ns] markers"),
    output: Path | None = typer.Option(None, "--output", "-o", help="Save to a .txt file"),
) -> None:
    """Extract a video's transcript without downloading the video."""
    if not is_valid_youtube_url(url):
        err_console.print(f"[red]Invalid URL:[/red] {url}")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    try:
        segments = Downloader().get_transcript(normalize_url(url), lang=lang)
    except YtdlError as exc:
        err_console.print(f"[red]Failed:[/red] {exc}")
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED) from exc

    if not segments:
        err_console.print(f"[yellow]No transcript available for language: {lang}[/yellow]")
        raise typer.Exit(exit_codes.PARTIAL_SUCCESS)

    text = transcript_to_text(segments, with_timestamps=timestamps)
    if output:
        output.write_text(text)
        console.print(f"[green]Saved[/green] {output}")
    else:
        console.print(text)
