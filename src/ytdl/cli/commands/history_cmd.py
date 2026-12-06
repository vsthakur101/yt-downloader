from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from ytdl import exit_codes
from ytdl.cli.output import emit, is_json_mode
from ytdl.database.connection import DEFAULT_DB_PATH, backup_database, restore_database
from ytdl.models import JobStatus
from ytdl.services.history_service import HistoryService
from ytdl.services.queue_service import QueueService

console = Console()
err_console = Console(stderr=True)

history_app = typer.Typer(help="Search and manage download history.")


def _service() -> HistoryService:
    return HistoryService()


@history_app.command("list")
def list_(
    status: JobStatus | None = typer.Option(None, "--status"),
    limit: int = typer.Option(50, "--limit"),
) -> None:
    """List recent downloads, newest first."""
    records = _service().search(status=status, limit=limit)
    if is_json_mode():
        emit([r.model_dump(mode="json") for r in records])
        return
    table = Table("ID", "Title", "Quality", "Format", "Status", "Created")
    for r in records:
        table.add_row(
            str(r.id), r.title[:50], r.selected_quality, r.output_format,
            r.status.value, str(r.created_at),
        )
    console.print(table)


@history_app.command("search")
def search(query: str = typer.Argument(...)) -> None:
    """Search download history by title."""
    records = _service().search(query=query)
    if is_json_mode():
        emit([r.model_dump(mode="json") for r in records])
        return
    table = Table("ID", "Title", "Status", "Output path")
    for r in records:
        table.add_row(str(r.id), r.title[:50], r.status.value, r.output_path)
    console.print(table)


@history_app.command("export")
def export(
    output: Path = typer.Option(..., "--output", "-o"),
    fmt: str = typer.Option("csv", "--format", help="csv|json"),
) -> None:
    """Export the full download history."""
    if fmt not in ("csv", "json"):
        err_console.print("[red]Error:[/red] --format must be csv or json")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    records = _service().search(limit=100_000)
    _service().export(records, output, fmt)
    console.print(f"[green]Exported {len(records)} records[/green] -> {output}")


@history_app.command("retry-failed")
def retry_failed() -> None:
    """Re-queue every failed download for another attempt."""
    failed = _service().failed()
    if not failed:
        console.print("No failed downloads to retry.")
        return
    queue = QueueService()
    for record in failed:
        queue.add(record.source_url)
    console.print(f"[green]Re-queued {len(failed)} failed downloads.[/green]")


@history_app.command("missing")
def missing() -> None:
    """List completed downloads whose output file is no longer on disk."""
    records = _service().missing_files()
    if is_json_mode():
        emit([r.model_dump(mode="json") for r in records])
        return
    if not records:
        console.print("No missing files.")
        return
    table = Table("ID", "Title", "Output path")
    for r in records:
        table.add_row(str(r.id), r.title[:50], r.output_path)
    console.print(table)


@history_app.command("backup")
def backup(
    output: Path = typer.Argument(..., help="Destination file for the database copy"),
) -> None:
    """Back up the history/queue database to a file."""
    backup_database(output)
    console.print(f"[green]Backed up[/green] {DEFAULT_DB_PATH} -> {output}")


@history_app.command("restore")
def restore(
    source: Path = typer.Argument(..., help="Backup file previously made with `history backup`"),
    confirm: bool = typer.Option(
        False, "--confirm", help="Actually overwrite the live database",
    ),
) -> None:
    """Restore the history/queue database from a backup file."""
    if not source.exists():
        err_console.print(f"[red]Error:[/red] {source} does not exist")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    if not confirm:
        console.print(
            f"[yellow]Dry run[/yellow] — would overwrite {DEFAULT_DB_PATH} with {source}. "
            "Pass --confirm to do it.",
        )
        return
    restore_database(source)
    console.print(f"[green]Restored[/green] {DEFAULT_DB_PATH} <- {source}")
