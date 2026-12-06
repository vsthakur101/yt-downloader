from __future__ import annotations

import typer
from rich.console import Console

from ytdl import exit_codes
from ytdl.core.diagnostics import run_diagnostics

console = Console()


def doctor(
    network: bool = typer.Option(
        False, "--network", help="Also check connectivity to youtube.com",
    ),
) -> None:
    """Check that required and optional dependencies are available."""
    console.print("[bold]YTDL System Diagnostics[/bold]\n")
    checks = run_diagnostics(check_network=network)
    hard_failure = False
    for check in checks:
        if check.passed:
            console.print(f"[green][PASS][/green] {check.name}: {check.detail}")
        else:
            is_optional = "optional" in check.detail
            tag = "[yellow][WARN][/yellow]" if is_optional else "[red][FAIL][/red]"
            console.print(f"{tag} {check.name}: {check.detail}")
            hard_failure = hard_failure or not is_optional

    console.print()
    if hard_failure:
        console.print("[red]System is not ready. Install the missing dependencies above.[/red]")
        raise typer.Exit(exit_codes.MISSING_DEPENDENCY)
    console.print("[green]System is ready.[/green]")
