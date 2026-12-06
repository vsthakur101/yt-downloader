from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from ytdl import exit_codes
from ytdl.config.loader import load_config
from ytdl.core.downloader import Downloader
from ytdl.core.url_utils import is_valid_youtube_url, normalize_url
from ytdl.exceptions import YtdlError
from ytdl.models import Quality
from ytdl.services.history_service import HistoryService
from ytdl.ui.progress import PlaylistProgress

console = Console()
err_console = Console(stderr=True)
_config = load_config()


def sync(
    url: str = typer.Argument(..., help="Playlist URL"),
    quality: Quality = typer.Option(_config.general.default_quality, "--quality", "-q"),
    output: Path = typer.Option(_config.general.output_directory, "--output", "-o"),
    workers: int = typer.Option(_config.download.workers, "--workers", "-w", min=1, max=16),
) -> None:
    """Download only the playlist's videos not already downloaded at this quality."""
    if not is_valid_youtube_url(url):
        err_console.print(f"[red]Invalid URL:[/red] {url}")
        raise typer.Exit(exit_codes.INVALID_INPUT)

    history = HistoryService()
    already_have = history.completed_video_ids(quality.value, "mp4")
    downloader = Downloader()
    normalized = normalize_url(url)
    try:
        with PlaylistProgress(title=url) as progress:
            results = downloader.download_playlist(
                normalized, quality=quality, output_dir=output, workers=workers,
                progress_hook=progress.hook, skip_video_ids=already_have,
            )
    except YtdlError as exc:
        err_console.print(f"[red]Failed:[/red] {exc}")
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED) from exc

    if not results:
        console.print("Already up to date — no new videos.")
        return

    for result in results:
        if result.success:
            history.record_result(result, normalized, output_format="mp4")
        else:
            err_console.print(f"[yellow]Skipped:[/yellow] {result.title}: {result.error}")

    succeeded = sum(1 for r in results if r.success)
    console.print(f"[green]Synced {succeeded}/{len(results)} new videos[/green]")
    if succeeded < len(results):
        raise typer.Exit(exit_codes.PARTIAL_SUCCESS)
