"""Session-wide test hygiene: every CLI invocation runs the root callback,
which configures logging from the (real) default config. Without this, a
plain `CliRunner.invoke(app, ...)` would write log files into the real
user log directory during `pytest` runs."""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _redirect_log_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("ytdl.core.logging_setup.LOG_DIR", str(tmp_path / "logs"))
