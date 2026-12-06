"""Shared --proxy/--limit-rate handling for the download-ish CLI commands."""

from __future__ import annotations

import re
from typing import Any

_RATE_RE = re.compile(r"^(\d+(?:\.\d+)?)\s*([KMG]?)$", re.IGNORECASE)
_RATE_MULTIPLIERS = {"": 1, "K": 1024, "M": 1024**2, "G": 1024**3}


def parse_bytes_rate(value: str) -> int:
    """Parse a human rate like "5M" or "500K" into bytes/second."""
    match = _RATE_RE.match(value.strip())
    if not match:
        raise ValueError(f"Invalid rate limit: {value!r} (expected e.g. 500K, 5M)")
    number, suffix = match.groups()
    return int(float(number) * _RATE_MULTIPLIERS[suffix.upper()])


def network_extra_opts(proxy: str | None, limit_rate: str | None) -> dict[str, Any]:
    opts: dict[str, Any] = {}
    if proxy:
        opts["proxy"] = proxy
    if limit_rate:
        opts["ratelimit"] = parse_bytes_rate(limit_rate)
    return opts
