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

_VALID_FORMATS = {"jpg", "png", "webp"}


def thumbnail(
    url: str = typer.Argument(...),
    fmt: str = typer.Option("jpg", "--format", "-f", help="jpg|png|webp"),
    output: Path = typer.Option(_config.general.output_directory, "--output", "-o"),
) -> None:
    """Download a video's thumbnail without downloading the video."""
    if fmt not in _VALID_FORMATS:
        err_console.print(f"[red]Unsupported format:[/red] {fmt}")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    if not is_valid_youtube_url(url):
        err_console.print(f"[red]Invalid URL:[/red] {url}")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    try:
        path = Downloader().download_thumbnail(normalize_url(url), fmt=fmt, output_dir=output)
    except YtdlError as exc:
        err_console.print(f"[red]Failed:[/red] {exc}")
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED) from exc

    if path is None:
        err_console.print("[yellow]No thumbnail available.[/yellow]")
        raise typer.Exit(exit_codes.PARTIAL_SUCCESS)
    console.print(f"[green]Saved[/green] {path}")
