from __future__ import annotations

from rich.console import Console
from rich.table import Table

from ytdl.cli.output import emit, is_json_mode
from ytdl.services.history_service import HistoryService

console = Console()


def stats() -> None:
    """Show aggregate download statistics."""
    data = HistoryService().stats()
    if is_json_mode():
        emit(data)
        return
    table = Table(show_header=False)
    table.add_row("Total downloads", str(data["total"]))
    table.add_row("Completed", str(data["completed"] or 0))
    table.add_row("Failed", str(data["failed"] or 0))
    table.add_row("Total size", f"{(data['total_bytes'] or 0) / 1_073_741_824:.2f} GiB")
    console.print(table)
