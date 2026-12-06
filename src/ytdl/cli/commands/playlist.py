from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from ytdl import exit_codes
from ytdl.core.downloader import DEFAULT_OUTPUT_DIR, Downloader
from ytdl.core.url_utils import is_valid_youtube_url, normalize_url
from ytdl.exceptions import YtdlError
from ytdl.models import Quality
from ytdl.ui.progress import DownloadProgress

console = Console()
err_console = Console(stderr=True)


def playlist(
    url: str = typer.Argument(..., help="YouTube playlist URL"),
    quality: Quality = typer.Option(Quality.BEST, "--quality", "-q"),
    items: str | None = typer.Option(None, "--items", help='e.g. "1-5,8,12"'),
    output: Path = typer.Option(DEFAULT_OUTPUT_DIR, "--output", "-o"),
) -> None:
    """Download an entire playlist, or a selected range/set of its items."""
    if not is_valid_youtube_url(url):
        err_console.print(f"[red]Invalid URL:[/red] {url}")
        raise typer.Exit(exit_codes.INVALID_INPUT)

    downloader = Downloader()
    try:
        with DownloadProgress() as progress:
            results = downloader.download_playlist(
                normalize_url(url), quality=quality, items=items,
                output_dir=output, progress_hook=progress.hook,
            )
    except YtdlError as exc:
        err_console.print(f"[red]Failed:[/red] {exc}")
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED) from exc

    succeeded = sum(1 for r in results if r.success)
    console.print(f"[green]{succeeded}/{len(results)} items downloaded[/green]")
    if succeeded < len(results):
        raise typer.Exit(exit_codes.PARTIAL_SUCCESS)
