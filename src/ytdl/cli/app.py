from __future__ import annotations

import sys

import typer
from rich.console import Console

from ytdl import __version__
from ytdl.cli.commands.audio import audio
from ytdl.cli.commands.doctor import doctor
from ytdl.cli.commands.download import download
from ytdl.cli.commands.info import formats, info
from ytdl.cli.commands.playlist import playlist

console = Console()

app = typer.Typer(
    name="ytdl",
    help="YTDL - YouTube Download Manager",
    no_args_is_help=False,
    add_completion=True,
)

app.command()(download)
app.command()(playlist)
app.command()(audio)
app.command()(info)
app.command()(formats)
app.command()(doctor)


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"ytdl {__version__}")
        raise typer.Exit()


@app.callback(invoke_without_command=True)
def _root(
    ctx: typer.Context,
    version: bool = typer.Option(
        False, "--version", callback=_version_callback, is_eager=True,
    ),
) -> None:
    if ctx.invoked_subcommand is not None:
        return
    if sys.stdin.isatty() and sys.stdout.isatty():
        from ytdl.cli.interactive import run_interactive_menu

        run_interactive_menu()
    else:
        console.print(ctx.get_help())


def main() -> None:
    app()


if __name__ == "__main__":
    main()
