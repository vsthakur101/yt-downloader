from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from ytdl import exit_codes
from ytdl.adapters.ytdlp_adapter import YtdlpAdapter
from ytdl.cli.output import emit, is_json_mode
from ytdl.config.loader import load_config
from ytdl.core.downloader import Downloader
from ytdl.exceptions import YtdlError
from ytdl.models import Quality
from ytdl.services.batch_service import load_urls
from ytdl.ui.progress import DownloadProgress
from ytdl.utils.network_opts import network_extra_opts

console = Console()
err_console = Console(stderr=True)
_config = load_config()


def batch(
    file: Path = typer.Argument(..., help="TXT, CSV or JSON file of URLs"),
    quality: Quality = typer.Option(Quality.BEST, "--quality", "-q"),
    output: Path | None = typer.Option(None, "--output", "-o"),
    retry_file: Path | None = typer.Option(
        None, "--retry-file", help="Write failed URLs here for a later retry",
    ),
    proxy: str | None = typer.Option(None, "--proxy", help="HTTP(S)/SOCKS proxy URL"),
    limit_rate: str | None = typer.Option(
        _config.download.bandwidth_limit or None, "--limit-rate", help="e.g. 500K or 5M",
    ),
) -> None:
    """Download every URL listed in a TXT/CSV/JSON file."""
    valid_urls, invalid = load_urls(file)
    for entry in invalid:
        err_console.print(f"[yellow]Skipping invalid entry:[/yellow] {entry}")
    if not valid_urls:
        err_console.print("[red]No valid URLs found.[/red]")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    try:
        extra_opts = network_extra_opts(proxy, limit_rate)
    except ValueError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(exit_codes.INVALID_INPUT) from exc

    output_dir = output or _config.general.output_directory
    downloader = Downloader(YtdlpAdapter(extra_opts=extra_opts) if extra_opts else None)
    json_mode = is_json_mode()
    status_console = err_console if json_mode else console
    failed: list[str] = []
    succeeded_urls: list[str] = []
    status_console.print(f"Downloading {len(valid_urls)} URLs...")
    for i, url in enumerate(valid_urls, start=1):
        status_console.print(f"[{i}/{len(valid_urls)}] {url}")
        try:
            with DownloadProgress() as progress:
                downloader.download_video(
                    url, quality=quality, output_dir=output_dir, progress_hook=progress.hook,
                )
            succeeded_urls.append(url)
        except YtdlError as exc:
            err_console.print(f"[red]Failed:[/red] {url}: {exc}")
            failed.append(url)

    succeeded = len(succeeded_urls)
    if json_mode:
        emit({"total": len(valid_urls), "succeeded": succeeded_urls, "failed": failed})
    else:
        console.print(f"[green]{succeeded}/{len(valid_urls)} downloaded[/green]")
    if failed and retry_file:
        retry_file.write_text("\n".join(failed) + "\n")
        status_console.print(f"Failed URLs written to {retry_file}")
    if failed:
        raise typer.Exit(
            exit_codes.DOWNLOAD_FAILED if not succeeded else exit_codes.PARTIAL_SUCCESS,
        )
