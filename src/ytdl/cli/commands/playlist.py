from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from ytdl import exit_codes
from ytdl.adapters.ytdlp_adapter import YtdlpAdapter
from ytdl.config.loader import load_config
from ytdl.core.downloader import VALID_CONTAINERS, Downloader
from ytdl.core.url_utils import is_valid_youtube_url, normalize_url
from ytdl.exceptions import YtdlError
from ytdl.models import Quality
from ytdl.services.history_service import HistoryService
from ytdl.ui.progress import PlaylistProgress
from ytdl.utils.network_opts import network_extra_opts

console = Console()
err_console = Console(stderr=True)
_config = load_config()


def playlist(
    url: str = typer.Argument(..., help="YouTube playlist URL"),
    quality: Quality = typer.Option(_config.general.default_quality, "--quality", "-q"),
    container: str = typer.Option(
        _config.general.default_format, "--format",
        help="Output container: " + "|".join(sorted(VALID_CONTAINERS)),
    ),
    items: str | None = typer.Option(None, "--items", help='e.g. "1-5,8,12"'),
    output: Path = typer.Option(_config.general.output_directory, "--output", "-o"),
    workers: int = typer.Option(
        _config.download.workers, "--workers", "-w", min=1, max=16,
        help="Concurrent video downloads",
    ),
    proxy: str | None = typer.Option(None, "--proxy", help="HTTP(S)/SOCKS proxy URL"),
    limit_rate: str | None = typer.Option(
        _config.download.bandwidth_limit or None,
        "--limit-rate", help="Per-video bandwidth cap, e.g. 500K or 5M",
    ),
) -> None:
    """Download an entire playlist, or a selected range/set of its items, in parallel."""
    if not is_valid_youtube_url(url):
        err_console.print(f"[red]Invalid URL:[/red] {url}")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    if container not in VALID_CONTAINERS:
        err_console.print(
            f"[red]Error:[/red] --format must be one of {', '.join(sorted(VALID_CONTAINERS))}",
        )
        raise typer.Exit(exit_codes.INVALID_INPUT)
    try:
        extra_opts = network_extra_opts(proxy, limit_rate)
    except ValueError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(exit_codes.INVALID_INPUT) from exc

    downloader = Downloader(YtdlpAdapter(extra_opts=extra_opts) if extra_opts else None)
    normalized = normalize_url(url)
    try:
        with PlaylistProgress(title=url) as progress:
            results = downloader.download_playlist(
                normalized, quality=quality, items=items, container=container,
                output_dir=output, workers=workers, progress_hook=progress.hook,
            )
    except YtdlError as exc:
        err_console.print(f"[red]Failed:[/red] {exc}")
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED) from exc

    history = HistoryService()
    for result in results:
        if result.success:
            history.record_result(result, normalized, output_format=container)
        else:
            err_console.print(f"[yellow]Skipped:[/yellow] {result.title}: {result.error}")

    succeeded = sum(1 for r in results if r.success)
    console.print(f"[green]{succeeded}/{len(results)} items downloaded[/green]")
    if succeeded < len(results):
        raise typer.Exit(exit_codes.PARTIAL_SUCCESS)
