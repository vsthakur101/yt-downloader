from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from ytdl.config.loader import load_config

console = Console()
err_console = Console(stderr=True)
_config = load_config()

# yt-dlp's own leftover-file extensions: in-progress downloads (.part),
# its resume sidecar (.ytdl), and ffmpeg's merge/convert scratch files (.temp).
# Matching only these, only under the output directory, is what keeps this
# command from ever touching a file it doesn't own.
_TEMP_SUFFIXES = (".part", ".ytdl", ".temp")


def _find_temp_files(root: Path) -> list[Path]:
    if not root.exists():
        return []
    return [p for p in root.rglob("*") if p.is_file() and p.suffix in _TEMP_SUFFIXES]


def clean(
    output: Path = typer.Option(
        _config.general.output_directory, "--output", "-o", help="Directory to scan",
    ),
    confirm: bool = typer.Option(
        False, "--confirm", help="Actually delete the files found (default: preview only)",
    ),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Preview only, even if --confirm is also given",
    ),
) -> None:
    """Remove yt-dlp's own leftover temp files (.part/.ytdl/.temp) under the output directory.

    Never touches anything else: only files with those exact extensions,
    only under --output. Previews by default; pass --confirm to delete.
    """
    files = _find_temp_files(output)
    if not files:
        console.print("Nothing to clean.")
        return

    total_size = sum(f.stat().st_size for f in files)
    for f in files:
        console.print(f"  {f}")
    console.print(f"{len(files)} temp file(s), {total_size / 1_048_576:.1f} MiB")

    if not confirm or dry_run:
        console.print("[yellow]Dry run[/yellow] — pass --confirm to delete these files.")
        return

    deleted = 0
    for f in files:
        try:
            f.unlink()
            deleted += 1
        except OSError as exc:
            err_console.print(f"[red]Could not delete[/red] {f}: {exc}")
    console.print(f"[green]Deleted {deleted}/{len(files)} temp file(s).[/green]")
