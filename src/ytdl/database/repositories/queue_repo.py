"""CRUD for the queue_jobs table."""

from __future__ import annotations

import sqlite3

from ytdl.models import JobStatus, MediaKind, QueueJob


def _row_to_job(row: sqlite3.Row) -> QueueJob:
    return QueueJob(
        id=row["id"],
        url=row["url"],
        kind=MediaKind(row["kind"]),
        quality=row["quality"],
        output_dir=row["output_dir"],
        status=JobStatus(row["status"]),
        priority=row["priority"],
        retry_count=row["retry_count"],
        max_retries=row["max_retries"],
        error=row["error"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


class QueueRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def add(self, job: QueueJob) -> QueueJob:
        cursor = self._conn.execute(
            """INSERT INTO queue_jobs (url, kind, quality, output_dir, status, priority,
               max_retries) VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (job.url, job.kind.value, job.quality, job.output_dir, job.status.value,
             job.priority, job.max_retries),
        )
        self._conn.commit()
        return self.get(cursor.lastrowid)  # type: ignore[arg-type]

    def get(self, job_id: int) -> QueueJob:
        row = self._conn.execute(
            "SELECT * FROM queue_jobs WHERE id = ?", (job_id,),
        ).fetchone()
        if row is None:
            raise KeyError(f"No such job: {job_id}")
        return _row_to_job(row)

    def list(self, status: JobStatus | None = None) -> list[QueueJob]:
        if status is not None:
            rows = self._conn.execute(
                "SELECT * FROM queue_jobs WHERE status = ? ORDER BY priority DESC, id ASC",
                (status.value,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM queue_jobs ORDER BY priority DESC, id ASC",
            ).fetchall()
        return [_row_to_job(r) for r in rows]

    def update_status(
        self, job_id: int, status: JobStatus, error: str | None = None,
    ) -> None:
        self._conn.execute(
            """UPDATE queue_jobs SET status = ?, error = ?, updated_at = datetime('now')
               WHERE id = ?""",
            (status.value, error, job_id),
        )
        self._conn.commit()

    def increment_retry(self, job_id: int) -> None:
        self._conn.execute(
            """UPDATE queue_jobs SET retry_count = retry_count + 1, updated_at = datetime('now')
               WHERE id = ?""",
            (job_id,),
        )
        self._conn.commit()

    def delete(self, job_id: int) -> None:
        self._conn.execute("DELETE FROM queue_jobs WHERE id = ?", (job_id,))
        self._conn.commit()

    def find_duplicate_pending(self, url: str) -> QueueJob | None:
        row = self._conn.execute(
            """SELECT * FROM queue_jobs WHERE url = ?
               AND status IN ('pending', 'queued', 'downloading') LIMIT 1""",
            (url,),
        ).fetchone()
        return _row_to_job(row) if row else None
