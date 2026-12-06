from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from ytdl import exit_codes
from ytdl.adapters.ytdlp_adapter import YtdlpAdapter
from ytdl.cli.output import emit, is_json_mode
from ytdl.core.downloader import Downloader
from ytdl.core.url_utils import is_valid_youtube_url, normalize_url
from ytdl.exceptions import YtdlError
from ytdl.models import VideoInfo

console = Console()
err_console = Console(stderr=True)


def info(
    url: str = typer.Argument(..., help="YouTube video URL"),
    save_json: Path | None = typer.Option(None, "--save-json", help="Write metadata to a file"),
    save_description: Path | None = typer.Option(
        None, "--save-description", help="Write the description to a .txt file",
    ),
) -> None:
    """Display video metadata before downloading."""
    if not is_valid_youtube_url(url):
        err_console.print(f"[red]Invalid URL:[/red] {url}")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    try:
        video = Downloader().get_info(normalize_url(url))
    except YtdlError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED) from exc

    if is_json_mode():
        emit(video.model_dump(mode="json"))
    else:
        _print_info_table(video)

    if save_json:
        save_json.write_text(video.model_dump_json(indent=2))
        console.print(f"[green]Saved metadata[/green] -> {save_json}")
    if save_description:
        save_description.write_text(video.description or "")
        console.print(f"[green]Saved description[/green] -> {save_description}")


def _print_info_table(video: VideoInfo) -> None:
    table = Table(show_header=False)
    table.add_row("Title", video.title)
    table.add_row("ID", video.id)
    table.add_row("Channel", video.channel or "-")
    table.add_row("Duration", f"{video.duration:.0f}s" if video.duration else "-")
    table.add_row("Views", str(video.view_count) if video.view_count is not None else "-")
    table.add_row("Upload date", video.upload_date or "-")
    if video.categories:
        table.add_row("Categories", ", ".join(video.categories))
    if video.tags:
        table.add_row("Tags", ", ".join(video.tags[:10]))
    if video.chapters:
        table.add_row("Chapters", str(len(video.chapters)))
    if video.is_playlist:
        table.add_row("Playlist items", str(video.playlist_count or "-"))
    console.print(table)


def formats(url: str = typer.Argument(..., help="YouTube video URL")) -> None:
    """List available formats (resolutions, codecs, estimated sizes)."""
    if not is_valid_youtube_url(url):
        err_console.print(f"[red]Invalid URL:[/red] {url}")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    try:
        raw = YtdlpAdapter().extract_info(normalize_url(url), download=False)
    except YtdlError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(exit_codes.DOWNLOAD_FAILED) from exc

    table = Table()
    for col in ("Format ID", "Ext", "Resolution", "FPS", "Codec", "Size"):
        table.add_column(col)
    for fmt in raw.get("formats", []):
        size = fmt.get("filesize") or fmt.get("filesize_approx")
        size_str = f"{size / 1_048_576:.1f} MiB" if size else "unknown"
        table.add_row(
            str(fmt.get("format_id", "-")),
            str(fmt.get("ext", "-")),
            fmt.get("resolution") or "audio only",
            str(fmt.get("fps") or "-"),
            fmt.get("vcodec") if fmt.get("vcodec") != "none" else fmt.get("acodec", "-"),
            size_str,
        )
    console.print(table)
