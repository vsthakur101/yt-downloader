"""Guided downloads shown when ytdl is run with no arguments in a terminal."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, parse_qsl, urlencode, urlparse

import questionary
import typer
from rich.console import Console

from ytdl import exit_codes
from ytdl.adapters.ytdlp_adapter import YtdlpAdapter
from ytdl.cli.interactive_commands import AUDIO_FORMAT_CHOICES, COMMAND_MENUS, run_command_menu
from ytdl.config.loader import load_config
from ytdl.core.downloader import Downloader
from ytdl.core.format_selector import available_video_heights
from ytdl.core.url_utils import is_valid_youtube_url, normalize_url
from ytdl.exceptions import YtdlError
from ytdl.models import Quality
from ytdl.services.history_service import HistoryService
from ytdl.ui.progress import DownloadProgress, PlaylistProgress
from ytdl.utils.network_opts import network_extra_opts

console = Console()

_VIDEO = "Download a single video"
_PLAYLIST = "Download a playlist"
_AUDIO = "Extract audio (MP3 and more)"
_EXIT = "Exit"


def _ask_url(playlist: bool) -> str | None:
    def validate(text: str) -> bool | str:
        url = text.strip()
        if not is_valid_youtube_url(url):
            return "Enter a YouTube URL."
        parsed = urlparse(url)
        if playlist and not parse_qs(parsed.query).get("list"):
            return "Enter a YouTube playlist URL with a list ID."
        if not playlist and parsed.path.rstrip("/") == "/playlist":
            return "Enter a video URL, or return to the menu to download a playlist."
        return True

    url = questionary.text(
        "YouTube playlist URL" if playlist else "YouTube video URL",
        validate=validate,
        instruction="(Ctrl+C to go back)",
    ).ask()
    if url is None:
        return None
    parsed = urlparse(url.strip())
    if playlist:
        query = urlencode({"list": parse_qs(parsed.query)["list"][0]})
        return f"https://www.youtube.com/playlist?{query}"
    if "list" in parse_qs(parsed.query):
        query = urlencode([(k, v) for k, v in parse_qsl(parsed.query) if k != "list"])
        parsed = parsed._replace(query=query)
    return normalize_url(parsed.geturl())


def _choose_video_format(
    sources: list[dict[str, set[int]]], default_format: str, default_quality: Quality,
) -> tuple[str, Quality] | None:
    containers = [container for container in sources[0] if all(container in s for s in sources)]
    if not containers:
        raise YtdlError("No common video format is available.")
    container = questionary.select(
        "Save video as",
        choices=[questionary.Choice(c.upper(), value=c) for c in containers],
        default=default_format if default_format in containers else containers[0],
    ).ask()
    if container is None:
        return None

    heights = [source[container] for source in sources]
    choices = [questionary.Choice("Best available", value=Quality.BEST)]
    for quality in reversed(list(Quality)):
        height = quality.height
        if height is None:
            continue
        count = sum(height in available for available in heights)
        if not count or not all(any(h <= height for h in available) for available in heights):
            continue
        label = quality.value
        if count < len(heights):
            label = f"Up to {label} ({count}/{len(heights)} videos offer {label})"
        choices.append(questionary.Choice(label, value=quality))

    default = default_quality if any(c.value == default_quality for c in choices) else Quality.BEST
    quality = questionary.select("Video quality", choices=choices, default=default).ask()
    return (container, quality) if quality is not None else None


def _guided_download(action: str) -> None:
    config = load_config()
    audio = action == _AUDIO
    playlist = action == _PLAYLIST
    if audio:
        source = questionary.select("Extract audio from", choices=["A video", "A playlist"]).ask()
        if source is None:
            return
        playlist = source == "A playlist"
    url = _ask_url(playlist)
    if url is None:
        return

    workers = min(16, max(1, config.download.workers))
    adapter = YtdlpAdapter(extra_opts=network_extra_opts(None, config.download.bandwidth_limit))
    sources: list[dict[str, set[int]]] = []

    def inspect_video(video_url: str) -> dict[str, set[int]]:
        try:
            video = adapter.extract_info(video_url, download=False, extra_opts={"noplaylist": True})
        except YtdlError:
            return {}
        return available_video_heights(video.get("formats") or [])

    with console.status("Checking YouTube for available formats…") as status:
        options = {"extract_flat": "in_playlist"} if playlist else {"noplaylist": True}
        info = adapter.extract_info(url, download=False, extra_opts=options)
        entries = [entry for entry in (info.get("entries") or []) if entry] if playlist else []
        if playlist and not entries:
            raise YtdlError("This playlist has no accessible videos.")
        if not playlist and "entries" in info:
            raise YtdlError("Enter a link to a single video.")
        if not audio:
            if playlist:
                video_urls = [
                    entry.get("url") or f"https://www.youtube.com/watch?v={entry['id']}"
                    for entry in entries if entry.get("url") or entry.get("id")
                ]
                status.update(f"Checking formats for {len(video_urls)} playlist videos…")
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    for checked, source in enumerate(pool.map(inspect_video, video_urls), start=1):
                        if source:
                            sources.append(source)
                        status.update(f"Checking formats ({checked}/{len(video_urls)} videos)…")
            else:
                source_formats = available_video_heights(info.get("formats") or [])
                if source_formats:
                    sources = [source_formats]

    title = info.get("title") or ("YouTube playlist" if playlist else "YouTube video")
    label = f"{title} ({len(entries)} videos)" if playlist else title
    console.print(label, markup=False, style="bold")
    if audio:
        audio_format = questionary.select(
            "Save audio as",
            choices=[questionary.Choice(fmt.upper(), value=fmt) for fmt in AUDIO_FORMAT_CHOICES],
            default=config.audio.format if config.audio.format in AUDIO_FORMAT_CHOICES else "mp3",
        ).ask()
        if audio_format is None:
            return
    else:
        if not sources:
            raise YtdlError("Could not find downloadable video and audio streams.")
        if playlist and len(sources) < len(entries):
            console.print(
                f"[yellow]Found formats for {len(sources)} of {len(entries)} videos. "
                "The downloader will attempt every item.[/yellow]",
            )
        selection = _choose_video_format(
            sources, config.general.default_format, config.general.default_quality,
        )
        if selection is None:
            return
        container, quality = selection

    output = config.general.output_directory.expanduser()
    console.print(f"Downloading to {output}", markup=False)
    downloader = Downloader(adapter)
    progress = PlaylistProgress(title=url) if playlist else DownloadProgress()
    with progress:
        if playlist and audio:
            results = downloader.download_playlist_audio(
                url, audio_format=audio_format, bitrate=config.audio.bitrate,
                output_dir=output, workers=workers, progress_hook=progress.hook,
            )
        elif playlist:
            results = downloader.download_playlist(
                url, quality=quality, container=container, match_container=True,
                output_dir=output, workers=workers, progress_hook=progress.hook,
            )
        elif audio:
            results = [downloader.download_audio(
                url, audio_format=audio_format, bitrate=config.audio.bitrate,
                output_dir=output, progress_hook=progress.hook,
            )]
        else:
            results = [downloader.download_video(
                url, quality=quality, container=container, match_container=True,
                output_dir=output, progress_hook=progress.hook,
            )]

    history = HistoryService()
    saved = [result for result in results if result.success]
    for item in saved:
        history.record_result(item, url, output_format=audio_format if audio else container)
    for item in results:
        if not item.success:
            console.print(f"Skipped {item.title}: {item.error}", style="yellow", markup=False)
    if playlist:
        console.print(
            f"{len(saved)}/{len(results)} items downloaded", style="green" if saved else "red",
        )
        if saved:
            console.print(f"Saved in {saved[0].output_path.parent}", markup=False)
    elif saved:
        console.print(f"Saved {saved[0].output_path}", style="green", markup=False)


def run_interactive_menu() -> None:
    console.print("[bold]YTDL · YouTube Download Manager[/bold]")
    while True:
        choice = questionary.select(
            "What would you like to do?",
            choices=[_VIDEO, _PLAYLIST, _AUDIO, *COMMAND_MENUS, _EXIT],
            instruction="(↑/↓ to move, Enter to select)",
        ).ask()
        if choice is None or choice == _EXIT:
            break
        try:
            if choice in COMMAND_MENUS:
                run_command_menu(choice)
            else:
                _guided_download(choice)
        except typer.Exit:
            pass
        except (YtdlError, ValueError) as exc:
            console.print(f"Error: {exc}", style="red", markup=False)
        except KeyboardInterrupt:
            console.print("\n[yellow]Cancelled.[/yellow]")
            break

    raise SystemExit(exit_codes.SUCCESS)
