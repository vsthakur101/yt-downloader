from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from ytdl import exit_codes
from ytdl.adapters.ytdlp_adapter import YtdlpAdapter
from ytdl.config.loader import load_config
from ytdl.config.profiles import get_profile
from ytdl.core.downloader import VALID_CONTAINERS, Downloader
from ytdl.core.url_utils import extract_video_id, is_valid_youtube_url, normalize_url
from ytdl.exceptions import ConfigError, YtdlError
from ytdl.models import Quality
from ytdl.services.history_service import HistoryService
from ytdl.ui.progress import DownloadProgress
from ytdl.utils.network_opts import network_extra_opts

console = Console()
err_console = Console(stderr=True)
_config = load_config()


def download(
    urls: list[str] = typer.Argument(..., help="One or more YouTube video URLs"),
    quality: Quality | None = typer.Option(None, "--quality", "-q"),
    container: str | None = typer.Option(
        None, "--format", help="Output container: " + "|".join(sorted(VALID_CONTAINERS)),
    ),
    profile: str | None = typer.Option(
        None, "--profile", help="Apply a named profile (see `ytdl profile list`)",
    ),
    output: Path = typer.Option(_config.general.output_directory, "--output", "-o"),
    format_id: str | None = typer.Option(None, "--format-id", help="Explicit yt-dlp format id"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show what would be downloaded"),
    force: bool = typer.Option(
        False, "--force", help="Re-download even if this quality/format was already downloaded",
    ),
    proxy: str | None = typer.Option(None, "--proxy", help="HTTP(S)/SOCKS proxy URL"),
    limit_rate: str | None = typer.Option(
        _config.download.bandwidth_limit or None,
        "--limit-rate", help="Bandwidth cap, e.g. 500K or 5M",
    ),
) -> None:
    """Download one or more single YouTube videos."""
    profile_settings: dict[str, str] = {}
    if profile:
        try:
            profile_settings = get_profile(_config, profile)
        except ConfigError as exc:
            err_console.print(f"[red]Error:[/red] {exc}")
            raise typer.Exit(exit_codes.INVALID_INPUT) from exc

    # Precedence: explicit CLI flag > selected profile > config file default.
    effective_quality = quality or Quality(
        profile_settings.get("quality", _config.general.default_quality.value),
    )
    effective_container = container or profile_settings.get(
        "format", _config.general.default_format,
    )
    if effective_container not in VALID_CONTAINERS:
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
    history = HistoryService()
    failures = 0

    for url in urls:
        if not is_valid_youtube_url(url):
            err_console.print(f"[red]Invalid URL, skipping:[/red] {url}")
            failures += 1
            continue
        normalized = normalize_url(url)

        if dry_run:
            try:
                info = downloader.get_info(normalized)
            except YtdlError as exc:
                err_console.print(f"[red]Error:[/red] {exc}")
                failures += 1
                continue
            console.print(
                f"[bold]{info.title}[/bold] ({info.id}) -> quality={effective_quality.value}",
            )
            continue

        video_id = extract_video_id(normalized)
        if (
            video_id and not force and _config.download.skip_existing
            and history.is_duplicate(video_id, effective_quality.value, effective_container)
        ):
            console.print(
                f"[yellow]Skipping[/yellow] {url}: already downloaded at "
                f"{effective_quality.value} ({effective_container}) — use --force to re-download",
            )
            continue

        try:
            with DownloadProgress() as progress:
                result = downloader.download_video(
                    normalized, quality=effective_quality, format_id=format_id,
                    container=effective_container, output_dir=output,
                    progress_hook=progress.hook,
                )
            history.record_result(result, normalized, output_format=effective_container)
            console.print(
                f"[green]Downloaded[/green] {result.title} "
                f"({result.actual_resolution or 'unknown resolution'}) -> {result.output_path}"
            )
        except YtdlError as exc:
            err_console.print(f"[red]Failed:[/red] {url}: {exc}")
            failures += 1

    if failures and failures == len(urls):
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED)
    if failures:
        raise typer.Exit(exit_codes.PARTIAL_SUCCESS)
