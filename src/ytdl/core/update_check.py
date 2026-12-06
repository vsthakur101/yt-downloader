"""Install-method detection for `ytdl update`. Never runs anything itself —
only recommends the right trusted package manager command, per the project's
rule against executing arbitrary remote update scripts."""

from __future__ import annotations

import sys
from pathlib import Path

_INSTALL_COMMANDS = {
    "pipx": "pipx upgrade ytdl",
    "uv-tool": "uv tool upgrade ytdl",
    "homebrew": "brew upgrade ytdl",
    "source": "git pull && uv sync",
    "pip": "pip install --upgrade ytdl",
}


def detect_install_method(executable: str | None = None) -> str:
    """Best-effort guess at how `ytdl` was installed, from the running interpreter's path."""
    # Deliberately not .resolve()d: a uv/venv interpreter is often a symlink to a
    # shared Python outside the project, and following it would hide the checkout.
    exe_path = Path(executable or sys.executable).absolute()
    exe_str = str(exe_path)
    if "pipx" in exe_str:
        return "pipx"
    if "uv" in exe_str and "tools" in exe_str:
        return "uv-tool"
    if "Cellar" in exe_str or "homebrew" in exe_str.lower():
        return "homebrew"
    repo_root = next(
        (p for p in exe_path.parents if (p / "pyproject.toml").exists() and (p / ".git").exists()),
        None,
    )
    if repo_root is not None:
        return "source"
    return "pip"


def update_command_for(method: str) -> str:
    return _INSTALL_COMMANDS[method]
