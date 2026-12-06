from __future__ import annotations

import typer
from rich.console import Console

from ytdl import exit_codes
from ytdl.config.loader import CONFIG_FILE, load_config, reset_config, save_config, set_config_value
from ytdl.exceptions import ConfigError

console = Console()
err_console = Console(stderr=True)

config_app = typer.Typer(help="View and edit the persisted configuration.")


@config_app.command("show")
def show() -> None:
    """Print the effective configuration (file + env overrides applied)."""
    config = load_config()
    console.print_json(data=config.model_dump(mode="json"))


@config_app.command("set")
def set_value(
    key: str = typer.Argument(..., help='e.g. "general.default_quality"'),
    value: str = typer.Argument(...),
) -> None:
    """Set a single configuration value, validating it before saving."""
    config = load_config()
    try:
        updated = set_config_value(config, key, value)
    except ConfigError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(exit_codes.INVALID_INPUT) from exc
    save_config(updated)
    console.print(f"[green]Set[/green] {key} = {value}")


@config_app.command("reset")
def reset() -> None:
    """Reset the configuration file to application defaults."""
    reset_config()
    console.print(f"[green]Configuration reset to defaults[/green] ({CONFIG_FILE})")
