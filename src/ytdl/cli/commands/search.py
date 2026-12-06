from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from ytdl import exit_codes
from ytdl.cli.output import emit, is_json_mode
from ytdl.config.loader import load_config
from ytdl.core.discovery import search_videos
from ytdl.core.downloader import Downloader
from ytdl.core.playlist_manager import parse_items_spec
from ytdl.exceptions import YtdlError
from ytdl.models import Quality
from ytdl.ui.progress import DownloadProgress

console = Console()
err_console = Console(stderr=True)
_config = load_config()


def search(
    query: str = typer.Argument(...),
    limit: int = typer.Option(10, "--limit", "-l"),
    download: str | None = typer.Option(
        None, "--download", help='Download selected results, e.g. "1,3" (1-based)',
    ),
    quality: Quality = typer.Option(_config.general.default_quality, "--quality", "-q"),
    output: Path = typer.Option(_config.general.output_directory, "--output", "-o"),
) -> None:
    """Search YouTube by keyword."""
    try:
        results = search_videos(query, limit=limit)
    except YtdlError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED) from exc

    if is_json_mode():
        emit([r.model_dump(mode="json") for r in results])
        return

    if not results:
        console.print("No results found.")
        return

    table = Table("#", "Title", "Channel", "Duration", "Published")
    for i, r in enumerate(results, start=1):
        duration = f"{int(r.duration // 60)}:{int(r.duration % 60):02d}" if r.duration else "-"
        table.add_row(str(i), r.title[:60], r.channel or "-", duration, r.upload_date or "-")
    console.print(table)

    if not download:
        return
    indices = parse_items_spec(download)
    downloader = Downloader()
    for i in indices:
        if not 1 <= i <= len(results):
            err_console.print(f"[yellow]Skipping out-of-range index:[/yellow] {i}")
            continue
        result = results[i - 1]
        with DownloadProgress() as progress:
            dl_result = downloader.download_video(
                result.url, quality=quality, output_dir=output, progress_hook=progress.hook,
            )
        console.print(f"[green]Downloaded[/green] {dl_result.title} -> {dl_result.output_path}")
