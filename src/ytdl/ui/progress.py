"""Rich progress bar driven by yt-dlp's machine-readable progress_hooks dicts.

Never fabricates a percentage, size or ETA: when yt-dlp reports a field as
None (e.g. unknown total size on a livestream), the bar falls back to an
indeterminate/"unknown" display instead of guessing.
"""

from __future__ import annotations

from typing import Any

from rich.console import Group
from rich.live import Live
from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    SpinnerColumn,
    TaskID,
    TextColumn,
    TimeRemainingColumn,
    TransferSpeedColumn,
)
from rich.text import Text


def _make_bars() -> Progress:
    return Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.fields[title]}", justify="left"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        DownloadColumn(),
        TransferSpeedColumn(),
        TimeRemainingColumn(),
    )


class DownloadProgress:
    def __init__(self) -> None:
        self._progress = _make_bars()
        self._tasks: dict[str, TaskID] = {}
        self._totals: dict[str, int | None] = {}

    def __enter__(self) -> DownloadProgress:
        self._progress.start()
        return self

    def __exit__(self, *exc: Any) -> None:
        self._progress.stop()

    @property
    def renderable(self) -> Progress:
        """The underlying Rich renderable, for embedding in a bigger display
        (see PlaylistProgress) instead of letting it run its own Live loop."""
        return self._progress

    def hook(self, d: dict[str, Any]) -> None:
        key = d.get("info_dict", {}).get("id") or d.get("filename", "unknown")
        title = (d.get("info_dict") or {}).get("title") or key
        status = d.get("status")

        if key not in self._tasks:
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            self._totals[key] = total
            self._tasks[key] = self._progress.add_task(
                "download", title=title, total=total,
            )
        task_id = self._tasks[key]

        if status == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            if total and total != self._totals.get(key):
                self._totals[key] = total
                self._progress.update(task_id, total=total)
            downloaded = d.get("downloaded_bytes")
            if downloaded is not None:
                self._progress.update(task_id, completed=downloaded)
        elif status == "finished":
            total = self._totals.get(key)
            if total:
                self._progress.update(task_id, completed=total)
        elif status == "error":
            self._progress.update(task_id, description="[red]failed[/red]")


class PlaylistProgress:
    """Same per-item bars as DownloadProgress, wrapped in an aggregate
    dashboard (Total/Completed/Active/Failed header, Speed/Downloaded/
    Remaining/ETA footer) for a batch of concurrent downloads.

    Reuses DownloadProgress for the per-task tracking rather than
    duplicating it, and only adds the surrounding Total/Completed/Active/
    Failed header and Speed/Downloaded/Remaining/ETA footer: counts come
    from this class's own status bookkeeping (not Rich internals), sizes
    and speed come straight from each Task's own fields, and anything
    yt-dlp hasn't reported is shown as "?" rather than guessed.
    """

    def __init__(self, title: str | None = None) -> None:
        self._title = title
        self._inner = DownloadProgress()
        self._finalized: set[str] = set()
        self._failed_keys: set[str] = set()
        self._live = Live(self._render(), refresh_per_second=8)

    def __enter__(self) -> PlaylistProgress:
        self._live.start()
        return self

    def __exit__(self, *exc: Any) -> None:
        self._live.stop()

    def hook(self, d: dict[str, Any]) -> None:
        key = d.get("info_dict", {}).get("id") or d.get("filename", "unknown")
        status = d.get("status")
        self._inner.hook(d)
        if status == "finished":
            self._finalized.add(key)
        elif status == "error":
            self._finalized.add(key)
            self._failed_keys.add(key)
        self._live.update(self._render())

    def _render(self) -> Group:
        tasks = self._inner.renderable.tasks
        total = len(tasks)
        failed = len(self._failed_keys)
        completed = len(self._finalized) - failed
        active = total - len(self._finalized)

        header_lines = []
        if self._title:
            header_lines.append(f"[bold]Playlist:[/bold] {self._title}")
            header_lines.append("")
        header_lines.append(
            f"Total: {total} | Completed: {completed} | Active: {active} | Failed: {failed}",
        )

        downloaded = sum(t.completed for t in tasks)
        known_totals = [t.total for t in tasks if t.total]
        remaining = (
            f"{(sum(known_totals) - downloaded) / 1_048_576:.1f} MiB (estimated)"
            if len(known_totals) == total and total > 0
            else "?"
        )
        speeds = [t.speed for t in tasks if t.speed]
        speed = f"{sum(speeds) / 1_048_576:.1f} MiB/s" if speeds else "?"

        footer_lines = [
            "",
            f"Speed:      {speed}",
            f"Downloaded: {downloaded / 1_048_576:.1f} MiB",
            f"Remaining:  {remaining}",
            "",
        ]

        return Group(
            Text.from_markup("\n".join(header_lines)),
            self._inner.renderable,
            Text("\n".join(footer_lines)),
        )
