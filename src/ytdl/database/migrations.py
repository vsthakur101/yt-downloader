"""Forward-only schema migrations, tracked via SQLite's PRAGMA user_version."""

from __future__ import annotations

import sqlite3

_MIGRATIONS: list[str] = [
    # v1
    """
    CREATE TABLE queue_jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        url TEXT NOT NULL,
        kind TEXT NOT NULL DEFAULT 'video',
        quality TEXT NOT NULL DEFAULT 'best',
        output_dir TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        priority INTEGER NOT NULL DEFAULT 0,
        retry_count INTEGER NOT NULL DEFAULT 0,
        max_retries INTEGER NOT NULL DEFAULT 3,
        error TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    CREATE INDEX idx_queue_jobs_status ON queue_jobs(status);

    CREATE TABLE download_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id INTEGER,
        video_id TEXT NOT NULL,
        playlist_id TEXT,
        source_url TEXT NOT NULL,
        title TEXT NOT NULL,
        selected_quality TEXT NOT NULL,
        actual_quality TEXT,
        output_format TEXT NOT NULL,
        output_path TEXT NOT NULL,
        file_size INTEGER,
        status TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        completed_at TEXT,
        retry_count INTEGER NOT NULL DEFAULT 0,
        error TEXT,
        profile TEXT,
        FOREIGN KEY (job_id) REFERENCES queue_jobs(id)
    );
    CREATE INDEX idx_history_video_id ON download_history(video_id);
    CREATE INDEX idx_history_status ON download_history(status);
    CREATE INDEX idx_history_created_at ON download_history(created_at);
    """,
]


def apply_migrations(conn: sqlite3.Connection) -> None:
    current = conn.execute("PRAGMA user_version").fetchone()[0]
    for version in range(current, len(_MIGRATIONS)):
        conn.executescript(_MIGRATIONS[version])
        conn.execute(f"PRAGMA user_version = {version + 1}")
    conn.commit()
