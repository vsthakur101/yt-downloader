from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from ytdl import exit_codes
from ytdl.config.loader import load_config
from ytdl.core.downloader import VALID_CONTAINERS, Downloader
from ytdl.core.url_utils import is_valid_youtube_url, normalize_url
from ytdl.exceptions import YtdlError
from ytdl.models import Quality
from ytdl.ui.progress import DownloadProgress
from ytdl.utils.time_spec import parse_timestamp

console = Console()
err_console = Console(stderr=True)
_config = load_config()


def clip(
    url: str = typer.Argument(...),
    start: str = typer.Option(..., "--start", help="e.g. 00:01:30"),
    end: str = typer.Option(..., "--end", help="e.g. 00:05:00"),
    quality: Quality = typer.Option(_config.general.default_quality, "--quality", "-q"),
    container: str = typer.Option(
        _config.general.default_format, "--format",
        help="Output container: " + "|".join(sorted(VALID_CONTAINERS)),
    ),
    frame_accurate: bool = typer.Option(
        False, "--frame-accurate", help="Exact cut via local re-encode (slower)",
    ),
    output: Path = typer.Option(_config.general.output_directory, "--output", "-o"),
) -> None:
    """Download only a time range of a video."""
    if not is_valid_youtube_url(url):
        err_console.print(f"[red]Invalid URL:[/red] {url}")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    try:
        start_s, end_s = parse_timestamp(start), parse_timestamp(end)
    except ValueError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(exit_codes.INVALID_INPUT) from exc
    if start_s >= end_s:
        err_console.print("[red]Error:[/red] --start must be before --end")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    if container not in VALID_CONTAINERS:
        err_console.print(
            f"[red]Error:[/red] --format must be one of {', '.join(sorted(VALID_CONTAINERS))}",
        )
        raise typer.Exit(exit_codes.INVALID_INPUT)

    console.print(
        "Downloading only the requested range where the source supports it "
        f"({'frame-accurate' if frame_accurate else 'fast approximate'} cut)."
    )
    try:
        with DownloadProgress() as progress:
            result = Downloader().download_clip(
                normalize_url(url), start_s, end_s, quality=quality, container=container,
                frame_accurate=frame_accurate, output_dir=output, progress_hook=progress.hook,
            )
    except YtdlError as exc:
        err_console.print(f"[red]Failed:[/red] {exc}")
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED) from exc

    console.print(f"[green]Saved clip[/green] {result.title} -> {result.output_path}")
