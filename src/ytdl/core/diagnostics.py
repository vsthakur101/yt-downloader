"""System diagnostics for `ytdl doctor`: checks what the app needs to run."""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from dataclasses import dataclass

import yt_dlp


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


def run_diagnostics() -> list[Check]:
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

    return checks
