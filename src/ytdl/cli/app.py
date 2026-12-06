from __future__ import annotations

import sys

import typer
from rich.console import Console

from ytdl import __version__
from ytdl.cli.commands.audio import audio
from ytdl.cli.commands.batch import batch
from ytdl.cli.commands.channel import channel
from ytdl.cli.commands.clean import clean
from ytdl.cli.commands.clip import clip
from ytdl.cli.commands.config_cmd import config_app
from ytdl.cli.commands.doctor import doctor
from ytdl.cli.commands.download import download
from ytdl.cli.commands.history_cmd import history_app
from ytdl.cli.commands.info import formats, info
from ytdl.cli.commands.playlist import playlist
from ytdl.cli.commands.profile_cmd import profile_app
from ytdl.cli.commands.queue_cmd import queue_app
from ytdl.cli.commands.search import search
from ytdl.cli.commands.stats import stats
from ytdl.cli.commands.subtitles import subtitles
from ytdl.cli.commands.sync import sync
from ytdl.cli.commands.thumbnail import thumbnail
from ytdl.cli.commands.transcript import transcript
from ytdl.cli.commands.update import update
from ytdl.cli.output import set_json_mode
from ytdl.config.loader import load_config
from ytdl.core.logging_setup import configure_logging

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
app.command()(batch)
app.command()(stats)
app.command()(subtitles)
app.command()(transcript)
app.command()(thumbnail)
app.command()(clip)
app.command()(search)
app.command()(channel)
app.command()(sync)
app.command()(update)
app.command()(clean)
app.add_typer(queue_app, name="queue")
app.add_typer(history_app, name="history")
app.add_typer(config_app, name="config")
app.add_typer(profile_app, name="profile")

# Short aliases for frequently used commands (hidden so `--help` stays uncluttered).
app.command(name="dl", hidden=True)(download)
app.command(name="pl", hidden=True)(playlist)
app.command(name="au", hidden=True)(audio)
app.command(name="ba", hidden=True)(batch)
app.command(name="se", hidden=True)(search)
app.command(name="doc", hidden=True)(doctor)
app.add_typer(queue_app, name="q", hidden=True)
app.add_typer(history_app, name="h", hidden=True)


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
    json_output: bool = typer.Option(
        False, "--json", help="Emit machine-readable JSON to stdout; logs go to stderr",
    ),
) -> None:
    set_json_mode(json_output)
    configure_logging(load_config().logging)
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
