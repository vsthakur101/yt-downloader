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
from ytdl.services.history_service import HistoryService
from ytdl.ui.progress import DownloadProgress

console = Console()
err_console = Console(stderr=True)
_config = load_config()

_VALID_FORMATS = {"mp3", "aac", "m4a", "wav", "flac", "opus", "ogg"}


def audio(
    url: str = typer.Argument(..., help="YouTube video (or playlist, with --playlist) URL"),
    audio_format: str = typer.Option(
        _config.audio.format, "--format", "-f", help="|".join(sorted(_VALID_FORMATS)),
    ),
    bitrate: str = typer.Option(
        _config.audio.bitrate, "--bitrate", "-b", help='e.g. "320k" or "best"',
    ),
    output: Path = typer.Option(_config.general.output_directory, "--output", "-o"),
) -> None:
    """Extract audio from a video without downloading the full video stream."""
    if audio_format not in _VALID_FORMATS:
        err_console.print(f"[red]Unsupported audio format:[/red] {audio_format}")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    if not is_valid_youtube_url(url):
        err_console.print(f"[red]Invalid URL:[/red] {url}")
        raise typer.Exit(exit_codes.INVALID_INPUT)

    downloader = Downloader()
    normalized = normalize_url(url)
    try:
        with DownloadProgress() as progress:
            result = downloader.download_audio(
                normalized, audio_format=audio_format, bitrate=bitrate,
                output_dir=output, progress_hook=progress.hook,
            )
    except YtdlError as exc:
        err_console.print(f"[red]Failed:[/red] {exc}")
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED) from exc

    HistoryService(get_connection()).record_result(result, normalized, output_format=audio_format)
    console.print(f"[green]Extracted audio[/green] {result.title} -> {result.output_path}")
