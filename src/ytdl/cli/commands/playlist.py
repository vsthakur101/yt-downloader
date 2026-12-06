from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from ytdl import exit_codes
from ytdl.config.loader import load_config
from ytdl.core.downloader import Downloader
from ytdl.core.url_utils import is_valid_youtube_url, normalize_url
from ytdl.database.connection import get_connection
from ytdl.exceptions import YtdlError
from ytdl.models import Quality
from ytdl.services.history_service import HistoryService
from ytdl.ui.progress import DownloadProgress

console = Console()
err_console = Console(stderr=True)
_config = load_config()


def playlist(
    url: str = typer.Argument(..., help="YouTube playlist URL"),
    quality: Quality = typer.Option(_config.general.default_quality, "--quality", "-q"),
    items: str | None = typer.Option(None, "--items", help='e.g. "1-5,8,12"'),
    output: Path = typer.Option(_config.general.output_directory, "--output", "-o"),
    workers: int = typer.Option(
        _config.download.workers, "--workers", "-w", min=1, max=16,
        help="Concurrent video downloads",
    ),
) -> None:
    """Download an entire playlist, or a selected range/set of its items, in parallel."""
    if not is_valid_youtube_url(url):
        err_console.print(f"[red]Invalid URL:[/red] {url}")
        raise typer.Exit(exit_codes.INVALID_INPUT)

    downloader = Downloader()
    normalized = normalize_url(url)
    try:
        with DownloadProgress() as progress:
            results = downloader.download_playlist(
                normalized, quality=quality, items=items, output_dir=output,
                workers=workers, progress_hook=progress.hook,
            )
    except YtdlError as exc:
        err_console.print(f"[red]Failed:[/red] {exc}")
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED) from exc

    history = HistoryService(get_connection())
    for result in results:
        if result.success:
            history.record_result(result, normalized, output_format="mp4")
        else:
            err_console.print(f"[yellow]Skipped:[/yellow] {result.title}: {result.error}")

    succeeded = sum(1 for r in results if r.success)
    console.print(f"[green]{succeeded}/{len(results)} items downloaded[/green]")
    if succeeded < len(results):
        raise typer.Exit(exit_codes.PARTIAL_SUCCESS)
