from __future__ import annotations

import typer
from rich.console import Console

from ytdl import __version__
from ytdl.core.update_check import detect_install_method, update_command_for

console = Console()
err_console = Console(stderr=True)


def update(
    check: bool = typer.Option(
        False, "--check", help="Only report the current version and how to update",
    ),
) -> None:
    """Show the installed version and the trusted command to update it.

    ytdl never downloads or executes update scripts itself; it only tells you
    which package manager installed it and what command to run.
    """
    method = detect_install_method()
    command = update_command_for(method)
    console.print(f"ytdl {__version__} (installed via {method})")
    if not check:
        err_console.print("[yellow]ytdl does not auto-update.[/yellow]")
    console.print(f"To update, run: [bold]{command}[/bold]")
