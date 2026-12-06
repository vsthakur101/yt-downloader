from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from ytdl import exit_codes
from ytdl.adapters.ytdlp_adapter import YtdlpAdapter
from ytdl.config.loader import load_config
from ytdl.config.profiles import get_profile
from ytdl.core.downloader import Downloader
from ytdl.core.url_utils import extract_video_id, is_valid_youtube_url, normalize_url
from ytdl.exceptions import ConfigError, YtdlError
from ytdl.services.history_service import HistoryService
from ytdl.ui.progress import DownloadProgress, PlaylistProgress
from ytdl.utils.network_opts import network_extra_opts

console = Console()
err_console = Console(stderr=True)
_config = load_config()

_VALID_FORMATS = {"mp3", "aac", "m4a", "wav", "flac", "opus", "ogg"}


def audio(
    url: str = typer.Argument(..., help="YouTube video or playlist URL"),
    audio_format: str | None = typer.Option(
        None, "--format", "-f", help="|".join(sorted(_VALID_FORMATS)),
    ),
    bitrate: str | None = typer.Option(
        None, "--bitrate", "-b", help='e.g. "320k" or "best"',
    ),
    profile: str | None = typer.Option(
        None, "--profile", help="Apply a named profile (see `ytdl profile list`)",
    ),
    output: Path = typer.Option(_config.general.output_directory, "--output", "-o"),
    playlist: bool = typer.Option(False, "--playlist", help="Treat URL as a playlist"),
    items: str | None = typer.Option(None, "--items", help='With --playlist, e.g. "1-5,8"'),
    workers: int = typer.Option(
        _config.download.workers, "--workers", "-w", min=1, max=16,
        help="With --playlist: concurrent extractions",
    ),
    force: bool = typer.Option(
        False, "--force", help="Re-extract even if this format was already downloaded",
    ),
    proxy: str | None = typer.Option(None, "--proxy", help="HTTP(S)/SOCKS proxy URL"),
    limit_rate: str | None = typer.Option(
        _config.download.bandwidth_limit or None, "--limit-rate", help="e.g. 500K or 5M",
    ),
) -> None:
    """Extract audio from a video (or playlist) without downloading full video streams."""
    profile_settings: dict[str, str] = {}
    if profile:
        try:
            profile_settings = get_profile(_config, profile)
        except ConfigError as exc:
            err_console.print(f"[red]Error:[/red] {exc}")
            raise typer.Exit(exit_codes.INVALID_INPUT) from exc

    audio_format = audio_format or profile_settings.get("audio_format", _config.audio.format)
    bitrate = bitrate or profile_settings.get("bitrate", _config.audio.bitrate)

    if audio_format not in _VALID_FORMATS:
        err_console.print(f"[red]Unsupported audio format:[/red] {audio_format}")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    if not is_valid_youtube_url(url):
        err_console.print(f"[red]Invalid URL:[/red] {url}")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    try:
        extra_opts = network_extra_opts(proxy, limit_rate)
    except ValueError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(exit_codes.INVALID_INPUT) from exc

    downloader = Downloader(YtdlpAdapter(extra_opts=extra_opts) if extra_opts else None)
    normalized = normalize_url(url)
    history = HistoryService()

    if playlist:
        try:
            with PlaylistProgress(title=url) as progress:
                results = downloader.download_playlist_audio(
                    normalized, audio_format=audio_format, bitrate=bitrate, items=items,
                    output_dir=output, workers=workers, progress_hook=progress.hook,
                )
        except YtdlError as exc:
            err_console.print(f"[red]Failed:[/red] {exc}")
            raise typer.Exit(exit_codes.DOWNLOAD_FAILED) from exc
        for result in results:
            if result.success:
                history.record_result(result, normalized, output_format=audio_format)
            else:
                err_console.print(f"[yellow]Skipped:[/yellow] {result.title}: {result.error}")
        succeeded = sum(1 for r in results if r.success)
        console.print(f"[green]{succeeded}/{len(results)} tracks extracted[/green]")
        if succeeded < len(results):
            raise typer.Exit(exit_codes.PARTIAL_SUCCESS)
        return

    video_id = extract_video_id(normalized)
    if (
        video_id and not force and _config.download.skip_existing
        and history.is_duplicate(video_id, f"{audio_format}@{bitrate}", audio_format)
    ):
        console.print(
            f"[yellow]Skipping[/yellow] {url}: already extracted as "
            f"{audio_format} — use --force to re-extract",
        )
        return

    try:
        with DownloadProgress() as progress:
            result = downloader.download_audio(
                normalized, audio_format=audio_format, bitrate=bitrate,
                output_dir=output, progress_hook=progress.hook,
            )
    except YtdlError as exc:
        err_console.print(f"[red]Failed:[/red] {exc}")
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED) from exc

    history.record_result(result, normalized, output_format=audio_format)
    console.print(f"[green]Extracted audio[/green] {result.title} -> {result.output_path}")
