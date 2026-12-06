"""Rich progress bar driven by yt-dlp's machine-readable progress_hooks dicts.

Never fabricates a percentage, size or ETA: when yt-dlp reports a field as
None (e.g. unknown total size on a livestream), the bar falls back to an
indeterminate/"unknown" display instead of guessing.
"""

from __future__ import annotations

from typing import Any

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


class DownloadProgress:
    def __init__(self) -> None:
        self._progress = Progress(
            SpinnerColumn(),
            TextColumn("[bold blue]{task.fields[title]}", justify="left"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            DownloadColumn(),
            TransferSpeedColumn(),
            TimeRemainingColumn(),
        )
        self._tasks: dict[str, TaskID] = {}
        self._totals: dict[str, int | None] = {}

    def __enter__(self) -> DownloadProgress:
        self._progress.start()
        return self

    def __exit__(self, *exc: Any) -> None:
        self._progress.stop()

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
