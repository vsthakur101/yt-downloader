from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from ytdl import exit_codes
from ytdl.cli.output import emit, is_json_mode
from ytdl.config.loader import load_config
from ytdl.core.url_utils import is_valid_youtube_url, normalize_url
from ytdl.models import JobStatus, MediaKind, Quality
from ytdl.services.queue_service import QueueService
from ytdl.ui.progress import DownloadProgress

console = Console()
err_console = Console(stderr=True)

queue_app = typer.Typer(help="Manage the persistent download queue.")


def _service() -> QueueService:
    return QueueService()


@queue_app.command("add")
def add(
    url: str = typer.Argument(...),
    kind: MediaKind = typer.Option(MediaKind.VIDEO, "--kind"),
    quality: Quality = typer.Option(Quality.BEST, "--quality", "-q"),
) -> None:
    """Add a URL to the queue without starting it."""
    if not is_valid_youtube_url(url):
        err_console.print(f"[red]Invalid URL:[/red] {url}")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    output_dir = load_config().general.output_directory
    job = _service().add(normalize_url(url), kind=kind, quality=quality, output_dir=output_dir)
    console.print(f"[green]Queued[/green] job #{job.id}: {job.url}")


@queue_app.command("list")
def list_(status: JobStatus | None = typer.Option(None, "--status")) -> None:
    """List queued jobs, optionally filtered by status."""
    jobs = _service().list(status)
    if is_json_mode():
        emit([job.model_dump(mode="json") for job in jobs])
        return
    table = Table("ID", "Status", "Kind", "Quality", "Retries", "URL")
    for job in jobs:
        table.add_row(
            str(job.id), job.status.value, job.kind.value, job.quality,
            f"{job.retry_count}/{job.max_retries}", job.url,
        )
    console.print(table)


@queue_app.command("start")
def start(
    workers: int = typer.Option(3, "--workers", "-w", min=1, max=16),
) -> None:
    """Process all pending/queued jobs with bounded concurrent workers."""
    with DownloadProgress() as progress:
        _service().start(max_workers=workers, progress_hook=progress.hook)
    console.print("[green]Queue processing finished.[/green]")


@queue_app.command("pause")
def pause(job_id: int = typer.Argument(...)) -> None:
    """Cooperatively pause a job (in-flight downloads stop at the next checkpoint)."""
    _service().pause(job_id)
    console.print(f"Pause requested for job #{job_id}")


@queue_app.command("resume")
def resume(job_id: int = typer.Argument(...)) -> None:
    _service().resume(job_id)
    console.print(f"[green]Resumed[/green] job #{job_id}")


@queue_app.command("cancel")
def cancel(job_id: int = typer.Argument(...)) -> None:
    _service().cancel(job_id)
    console.print(f"[yellow]Cancelled[/yellow] job #{job_id}")


@queue_app.command("retry")
def retry(job_id: int = typer.Argument(...)) -> None:
    _service().retry(job_id)
    console.print(f"[green]Re-queued[/green] job #{job_id}")


@queue_app.command("remove")
def remove(job_id: int = typer.Argument(...)) -> None:
    _service().remove(job_id)
    console.print(f"Removed job #{job_id}")
