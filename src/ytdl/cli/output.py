"""Global --json output-mode flag, shared across commands.

A tiny module-level flag set once by the root callback before a subcommand
runs, instead of threading a Context through every command signature. In
JSON mode a command prints one JSON document to stdout; everything else
(progress, confirmations, errors) goes to stderr, per the spec's
"structured data to stdout, logs to stderr" rule for automation.
"""

from __future__ import annotations

import json as _json
from typing import Any

_json_mode = False


def set_json_mode(enabled: bool) -> None:
    global _json_mode
    _json_mode = enabled


def is_json_mode() -> bool:
    return _json_mode


def emit(data: Any) -> None:
    print(_json.dumps(data, default=str))
