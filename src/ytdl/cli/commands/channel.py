from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from ytdl import exit_codes
from ytdl.config.loader import load_config
from ytdl.core.discovery import list_channel_videos
from ytdl.core.downloader import Downloader
from ytdl.exceptions import YtdlError
from ytdl.models import Quality, SearchResult
from ytdl.ui.progress import DownloadProgress

console = Console()
err_console = Console(stderr=True)
_config = load_config()


def channel(
    url: str = typer.Argument(..., help="Channel URL"),
    limit: int | None = typer.Option(None, "--limit", help="Most recent N uploads"),
    shorts: bool = typer.Option(False, "--shorts", help="List Shorts instead of uploads"),
    match: str | None = typer.Option(None, "--match", help="Only titles matching this regex"),
    exclude: str | None = typer.Option(None, "--exclude", help="Exclude titles matching regex"),
    quality: Quality = typer.Option(_config.general.default_quality, "--quality", "-q"),
    output: Path = typer.Option(_config.general.output_directory, "--output", "-o"),
    workers: int = typer.Option(_config.download.workers, "--workers", "-w", min=1, max=16),
    list_only: bool = typer.Option(False, "--list-only", help="List without downloading"),
) -> None:
    """Download (or list) a channel's uploads or Shorts, with optional filters."""
    try:
        videos = list_channel_videos(
            url, limit=limit, shorts_only=shorts, title_match=match, exclude_pattern=exclude,
        )
    except YtdlError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED) from exc

    if not videos:
        console.print("No videos found.")
        return

    table = Table("Title", "Video ID")
    for v in videos:
        table.add_row(v.title[:70], v.id)
    console.print(table)
    if list_only:
        return

    downloader = Downloader()
    failures = 0
    with DownloadProgress() as progress:

        def _download(video: SearchResult) -> None:
            downloader.download_video(
                video.url, quality=quality, output_dir=output, progress_hook=progress.hook,
            )

        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = {pool.submit(_download, v): v for v in videos}
            for future in as_completed(futures):
                v = futures[future]
                try:
                    future.result()
                    console.print(f"[green]Downloaded[/green] {v.title}")
                except YtdlError as exc:
                    err_console.print(f"[yellow]Skipped (unavailable):[/yellow] {v.title}: {exc}")
                    failures += 1

    if failures and failures == len(videos):
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED)
    if failures:
        raise typer.Exit(exit_codes.PARTIAL_SUCCESS)
