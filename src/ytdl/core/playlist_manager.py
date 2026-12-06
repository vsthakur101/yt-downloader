"""Playlist item-range parsing, e.g. "1-5,8,12" -> [1, 2, 3, 4, 5, 8, 12]."""

from __future__ import annotations


def parse_items_spec(spec: str) -> list[int]:
    items: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, end_s = part.split("-", 1)
            start, end = int(start_s), int(end_s)
            if start > end:
                raise ValueError(f"Invalid range (start > end): {part}")
            items.extend(range(start, end + 1))
        else:
            items.append(int(part))
    # dedupe while preserving first-seen order
    seen: set[int] = set()
    result = []
    for i in items:
        if i not in seen:
            seen.add(i)
            result.append(i)
    return result
