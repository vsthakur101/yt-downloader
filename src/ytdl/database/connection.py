"""Thread-safe SQLite connection with WAL mode, one connection per thread."""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

import platformdirs

from ytdl.database.migrations import apply_migrations

DEFAULT_DB_PATH = Path(platformdirs.user_data_dir("ytdl")) / "ytdl.db"

_local = threading.local()


def get_connection(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    cached = getattr(_local, "conn", None)
    if cached is not None and getattr(_local, "db_path", None) == db_path:
        return cached  # type: ignore[no-any-return]

    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    apply_migrations(conn)

    _local.conn = conn
    _local.db_path = db_path
    return conn


def close_connection() -> None:
    cached = getattr(_local, "conn", None)
    if cached is not None:
        cached.close()
        _local.conn = None


def backup_database(dest: Path, db_path: Path = DEFAULT_DB_PATH) -> None:
    """Copy the live database to `dest` via sqlite3's online backup API, which
    is safe to run against a database that's open elsewhere (unlike a raw
    file copy, it won't grab a half-written WAL checkpoint)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    source = get_connection(db_path)
    dest_conn = sqlite3.connect(dest)
    try:
        source.backup(dest_conn)
    finally:
        dest_conn.close()


def restore_database(src: Path, db_path: Path = DEFAULT_DB_PATH) -> None:
    """Overwrite the live database with the contents of a backup file."""
    close_connection()
    src_conn = sqlite3.connect(src)
    try:
        dest_conn = sqlite3.connect(db_path)
        try:
            src_conn.backup(dest_conn)
        finally:
            dest_conn.close()
    finally:
        src_conn.close()
