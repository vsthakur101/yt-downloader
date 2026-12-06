"""CRUD + search for the download_history table."""

from __future__ import annotations

import sqlite3

from ytdl.models import HistoryRecord, JobStatus


def _row_to_record(row: sqlite3.Row) -> HistoryRecord:
    return HistoryRecord(
        id=row["id"],
        job_id=row["job_id"],
        video_id=row["video_id"],
        playlist_id=row["playlist_id"],
        source_url=row["source_url"],
        title=row["title"],
        selected_quality=row["selected_quality"],
        actual_quality=row["actual_quality"],
        output_format=row["output_format"],
        output_path=row["output_path"],
        file_size=row["file_size"],
        status=JobStatus(row["status"]),
        created_at=row["created_at"],
        completed_at=row["completed_at"],
        retry_count=row["retry_count"],
        error=row["error"],
        profile=row["profile"],
    )


class HistoryRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def add(self, record: HistoryRecord) -> HistoryRecord:
        cursor = self._conn.execute(
            """INSERT INTO download_history
               (job_id, video_id, playlist_id, source_url, title, selected_quality,
                actual_quality, output_format, output_path, file_size, status,
                completed_at, retry_count, error, profile)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (record.job_id, record.video_id, record.playlist_id, record.source_url,
             record.title, record.selected_quality, record.actual_quality,
             record.output_format, record.output_path, record.file_size,
             record.status.value,
             record.completed_at.isoformat() if record.completed_at else None,
             record.retry_count,
             record.error, record.profile),
        )
        self._conn.commit()
        return self.get(cursor.lastrowid)  # type: ignore[arg-type]

    def get(self, record_id: int) -> HistoryRecord:
        row = self._conn.execute(
            "SELECT * FROM download_history WHERE id = ?", (record_id,),
        ).fetchone()
        if row is None:
            raise KeyError(f"No such history record: {record_id}")
        return _row_to_record(row)

    def find_duplicate(
        self, video_id: str, selected_quality: str, output_format: str,
    ) -> HistoryRecord | None:
        """A prior 720p MP4 download must not block a 1080p or MP3 one."""
        row = self._conn.execute(
            """SELECT * FROM download_history WHERE video_id = ? AND selected_quality = ?
               AND output_format = ? AND status = 'completed' LIMIT 1""",
            (video_id, selected_quality, output_format),
        ).fetchone()
        return _row_to_record(row) if row else None

    def search(
        self,
        query: str | None = None,
        status: JobStatus | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        output_format: str | None = None,
        limit: int = 100,
    ) -> list[HistoryRecord]:
        clauses: list[str] = []
        params: list[object] = []
        if query:
            clauses.append("title LIKE ?")
            params.append(f"%{query}%")
        if status:
            clauses.append("status = ?")
            params.append(status.value)
        if date_from:
            clauses.append("created_at >= ?")
            params.append(date_from)
        if date_to:
            clauses.append("created_at <= ?")
            params.append(date_to)
        if output_format:
            clauses.append("output_format = ?")
            params.append(output_format)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = self._conn.execute(
            f"SELECT * FROM download_history {where} ORDER BY created_at DESC LIMIT ?",
            (*params, limit),
        ).fetchall()
        return [_row_to_record(r) for r in rows]

    def failed(self) -> list[HistoryRecord]:
        return self.search(status=JobStatus.FAILED, limit=1000)

    def completed_video_ids(self, selected_quality: str, output_format: str) -> set[str]:
        """Used by `sync` to skip videos already downloaded at this quality/format."""
        rows = self._conn.execute(
            """SELECT video_id FROM download_history
               WHERE selected_quality = ? AND output_format = ? AND status = 'completed'""",
            (selected_quality, output_format),
        ).fetchall()
        return {r[0] for r in rows}

    def stats(self) -> dict[str, int]:
        row = self._conn.execute(
            """SELECT
                 COUNT(*) AS total,
                 SUM(status = 'completed') AS completed,
                 SUM(status = 'failed') AS failed,
                 COALESCE(SUM(file_size), 0) AS total_bytes
               FROM download_history""",
        ).fetchone()
        return dict(row)
