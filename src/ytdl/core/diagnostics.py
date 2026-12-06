"""System diagnostics for `ytdl doctor`: checks what the app needs to run."""

from __future__ import annotations

import importlib.util
import os
import platform
import shutil
import socket
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import yt_dlp

from ytdl import __version__
from ytdl.config.loader import load_config
from ytdl.database.connection import DEFAULT_DB_PATH, get_connection
from ytdl.exceptions import ConfigError


@dataclass
class Check:
    name: str
    passed: bool
    detail: str


def _tool_version(binary: str, *version_args: str) -> str | None:
    path = shutil.which(binary)
    if not path:
        return None
    try:
        out = subprocess.run(
            [path, *version_args], capture_output=True, text=True, timeout=5,
        )
        return out.stdout.strip().splitlines()[0] if out.stdout else "unknown version"
    except (OSError, subprocess.SubprocessError):
        return "unknown version"


def run_diagnostics(check_network: bool = False) -> list[Check]:
    """check_network is opt-in: it's the one check here that talks to the
    network, and the spec lists it as explicitly optional, so it's skipped
    by default rather than adding latency/flakiness to every `doctor` run."""
    checks: list[Check] = []

    checks.append(Check(
        "Operating system", True, f"{platform.system()} {platform.machine()}",
    ))

    py_ok = sys.version_info >= (3, 12)
    checks.append(Check(
        "Python", py_ok, platform.python_version(),
    ))

    checks.append(Check("yt-dlp", True, yt_dlp.version.__version__))

    ffmpeg_version = _tool_version("ffmpeg", "-version")
    checks.append(Check(
        "FFmpeg", ffmpeg_version is not None,
        ffmpeg_version or "not found — install from https://ffmpeg.org/download.html",
    ))

    ffprobe_version = _tool_version("ffprobe", "-version")
    checks.append(Check(
        "FFprobe", ffprobe_version is not None,
        ffprobe_version or "not found — ships alongside FFmpeg",
    ))

    deno_version = _tool_version("deno", "--version")
    checks.append(Check(
        "JavaScript runtime (deno)", deno_version is not None,
        deno_version or "not found — optional; needed for some signature challenges "
        "(install from https://deno.com)",
    ))

    checks.append(Check("Application version", True, __version__))

    has_ejs = importlib.util.find_spec("yt_dlp_ejs") is not None
    checks.append(Check(
        "yt-dlp-ejs", has_ejs,
        "installed" if has_ejs
        else "not found — optional; speeds up some signature challenges "
        "(pip install yt-dlp-ejs)",
    ))

    output_dir: Path | None = None
    try:
        output_dir = load_config().general.output_directory
        checks.append(Check("Configuration", True, "valid"))
    except ConfigError as exc:
        checks.append(Check("Configuration", False, str(exc)))

    if output_dir is not None:
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
            writable = os.access(output_dir, os.W_OK)
        except OSError:
            writable = False
        checks.append(Check(
            "Output directory permissions", writable,
            str(output_dir) if writable else f"{output_dir} is not writable",
        ))

        try:
            _total, _used, free = shutil.disk_usage(output_dir)
            free_gib = free / 1_073_741_824
            low_space = free_gib < 1.0
            checks.append(Check(
                "Disk space", not low_space,
                f"{free_gib:.1f} GiB free"
                + (" — optional; running low, downloads may fail" if low_space else ""),
            ))
        except OSError as exc:
            checks.append(Check("Disk space", False, str(exc)))

    try:
        get_connection(DEFAULT_DB_PATH).execute("SELECT 1").fetchone()
        checks.append(Check("Database", True, str(DEFAULT_DB_PATH)))
    except Exception as exc:  # broad: surface any DB failure as a diagnostic, not a crash
        checks.append(Check("Database", False, str(exc)))

    if check_network:
        try:
            socket.create_connection(("www.youtube.com", 443), timeout=3).close()
            checks.append(Check("Network connectivity", True, "reachable"))
        except OSError as exc:
            checks.append(Check("Network connectivity", False, f"optional; {exc}"))

    return checks
