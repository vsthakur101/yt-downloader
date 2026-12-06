from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from ytdl import exit_codes
from ytdl.config.loader import load_config, save_config
from ytdl.config.profiles import (
    create_profile,
    delete_profile,
    get_profile,
    list_profiles,
    update_profile,
)
from ytdl.exceptions import ConfigError

console = Console()
err_console = Console(stderr=True)

profile_app = typer.Typer(help="Manage reusable download profiles.")


@profile_app.command("list")
def list_() -> None:
    """List built-in and user-defined profiles."""
    config = load_config()
    table = Table("Name", "Settings")
    for name, settings in list_profiles(config).items():
        table.add_row(name, ", ".join(f"{k}={v}" for k, v in settings.items()))
    console.print(table)


@profile_app.command("create")
def create(
    name: str = typer.Argument(...),
    quality: str | None = typer.Option(None, "--quality"),
    container_format: str | None = typer.Option(None, "--format", help="Output container"),
    audio_format: str | None = typer.Option(None, "--audio-format"),
    bitrate: str | None = typer.Option(None, "--bitrate"),
) -> None:
    """Create or overwrite a user-defined profile."""
    settings = {
        k: v for k, v in {
            "quality": quality, "format": container_format,
            "audio_format": audio_format, "bitrate": bitrate,
        }.items() if v is not None
    }
    if not settings:
        err_console.print("[red]Error:[/red] provide at least one setting")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    config = load_config()
    try:
        updated = create_profile(config, name, settings)
    except ConfigError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(exit_codes.INVALID_INPUT) from exc
    save_config(updated)
    console.print(f"[green]Created profile[/green] {name}")


@profile_app.command("update")
def update(
    name: str = typer.Argument(...),
    quality: str | None = typer.Option(None, "--quality"),
    container_format: str | None = typer.Option(None, "--format", help="Output container"),
    audio_format: str | None = typer.Option(None, "--audio-format"),
    bitrate: str | None = typer.Option(None, "--bitrate"),
) -> None:
    """Update one or more settings of a user-defined profile."""
    settings = {
        k: v for k, v in {
            "quality": quality, "format": container_format,
            "audio_format": audio_format, "bitrate": bitrate,
        }.items() if v is not None
    }
    if not settings:
        err_console.print("[red]Error:[/red] provide at least one setting")
        raise typer.Exit(exit_codes.INVALID_INPUT)
    config = load_config()
    try:
        updated = update_profile(config, name, settings)
    except ConfigError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(exit_codes.INVALID_INPUT) from exc
    save_config(updated)
    console.print(f"[green]Updated profile[/green] {name}")


@profile_app.command("export")
def export(
    name: str = typer.Argument(...),
    output: Path = typer.Option(..., "--output", "-o"),
) -> None:
    """Export a profile's settings as a JSON file."""
    config = load_config()
    try:
        settings = get_profile(config, name)
    except ConfigError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(exit_codes.INVALID_INPUT) from exc
    output.write_text(json.dumps({name: settings}, indent=2))
    console.print(f"[green]Exported profile[/green] {name} -> {output}")


@profile_app.command("delete")
def delete(name: str = typer.Argument(...)) -> None:
    """Delete a user-defined profile."""
    config = load_config()
    try:
        updated = delete_profile(config, name)
    except ConfigError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(exit_codes.INVALID_INPUT) from exc
    save_config(updated)
    console.print(f"[green]Deleted profile[/green] {name}")
