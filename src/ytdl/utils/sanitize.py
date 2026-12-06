"""Filesystem-safety helpers: filename sanitization and path-traversal guards."""

from __future__ import annotations

import re

_WINDOWS_RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}
_ILLEGAL_CHARS_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_MAX_NAME_LEN = 150  # leaves room for an extension and OS path limits


def sanitize_filename(name: str, max_length: int = _MAX_NAME_LEN) -> str:
    """Make ``name`` safe to use as a single path component on any supported OS.

    Strips path separators (preventing path traversal), illegal/control
    characters, trailing dots/spaces (invalid on Windows), and renames
    Windows-reserved device names. Unicode is preserved.
    """
    name = name.strip()
    name = _ILLEGAL_CHARS_RE.sub("_", name)
    name = name.strip(". ")
    name = name.replace("..", "_")
    if not name:
        name = "untitled"
    stem = name.split(".")[0].upper()
    if stem in _WINDOWS_RESERVED:
        name = f"_{name}"
    if len(name) > max_length:
        name = name[:max_length].rstrip(". ") or "untitled"
    return name
