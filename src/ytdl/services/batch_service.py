"""Import a list of URLs from TXT, CSV or JSON for batch downloading."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from ytdl.core.url_utils import is_valid_youtube_url


def load_urls(path: Path) -> tuple[list[str], list[str]]:
    """Return (valid_urls, invalid_entries), deduplicated in first-seen order."""
    suffix = path.suffix.lower()
    if suffix == ".json":
        raw = json.loads(path.read_text())
        entries = raw if isinstance(raw, list) else raw.get("urls", [])
    elif suffix == ".csv":
        with path.open(newline="") as f:
            entries = [row[0] for row in csv.reader(f) if row]
    else:
        entries = path.read_text().splitlines()

    seen: set[str] = set()
    valid: list[str] = []
    invalid: list[str] = []
    for entry in entries:
        entry = str(entry).strip()
        if not entry or entry in seen:
            continue
        seen.add(entry)
        if is_valid_youtube_url(entry):
            valid.append(entry)
        else:
            invalid.append(entry)
    return valid, invalid
