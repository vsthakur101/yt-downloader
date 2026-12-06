"""Structured logging, configured from [logging] in the config file.

Centralized here (rather than each CLI command calling `logging.basicConfig`)
so there's exactly one place that decides the level/handlers, per the
architecture's "centralized exception handling" / "structured logging"
requirements.
"""

from __future__ import annotations

import logging
import os
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import platformdirs

from ytdl.config.models import LoggingConfig

LOG_DIR = platformdirs.user_log_dir("ytdl")
LOGGER_NAME = "ytdl"

_SENSITIVE_QUERY_PARAMS = {
    "token", "key", "signature", "password", "secret",
    "authorization", "api_key", "access_token",
}


def redact_url(url: str) -> str:
    """Strips sensitive query-string values from a URL before it's logged."""
    parsed = urlsplit(url)
    if not parsed.query:
        return url
    params = parse_qsl(parsed.query, keep_blank_values=True)
    if not any(k.lower() in _SENSITIVE_QUERY_PARAMS for k, _ in params):
        return url
    redacted = [
        (k, "REDACTED" if k.lower() in _SENSITIVE_QUERY_PARAMS else v) for k, v in params
    ]
    return urlunsplit(parsed._replace(query=urlencode(redacted)))


def configure_logging(config: LoggingConfig) -> None:
    """Idempotent: safe to call once per CLI invocation (the root callback
    does this), re-applying the current config each time rather than
    accumulating duplicate handlers."""
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(config.level)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
    if not config.save_to_file:
        logger.addHandler(logging.NullHandler())
        return
    os.makedirs(LOG_DIR, exist_ok=True)
    handler = logging.FileHandler(os.path.join(LOG_DIR, "ytdl.log"))
    handler.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s: %(message)s",
    ))
    logger.addHandler(handler)
