"""Records download outcomes and exposes search/export/duplicate-detection.

Opens its own thread-local connection per call (via `get_connection`) rather
than holding one at construction, so an instance can be safely shared across
worker threads (sqlite3 connections cannot cross thread boundaries).
"""

from __future__ import annotations

import csv
import json
from datetime import UTC, datetime
from pathlib import Path

from ytdl.database.connection import DEFAULT_DB_PATH, get_connection
from ytdl.database.repositories.history_repo import HistoryRepository
from ytdl.models import DownloadResult, HistoryRecord, JobStatus, QueueJob


class HistoryService:
    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self._db_path = db_path

    def _repo(self) -> HistoryRepository:
        return HistoryRepository(get_connection(self._db_path))

    def is_duplicate(self, video_id: str, quality: str, output_format: str) -> bool:
        return self._repo().find_duplicate(video_id, quality, output_format) is not None

    def completed_video_ids(self, quality: str, output_format: str) -> set[str]:
        return self._repo().completed_video_ids(quality, output_format)

    def record_result(
        self,
        result: DownloadResult,
        source_url: str,
        output_format: str,
        job: QueueJob | None = None,
        profile: str | None = None,
    ) -> HistoryRecord:
        record = HistoryRecord(
            job_id=job.id if job else None,
            video_id=result.video_id,
            source_url=source_url,
            title=result.title,
            selected_quality=result.requested_quality,
            actual_quality=result.actual_resolution,
            output_format=output_format,
            output_path=str(result.output_path),
            file_size=result.file_size,
            status=JobStatus.COMPLETED if result.success else JobStatus.FAILED,
            created_at=datetime.now(UTC),
            completed_at=datetime.now(UTC) if result.success else None,
            error=result.error,
            profile=profile,
        )
        return self._repo().add(record)

    def search(self, **kwargs: object) -> list[HistoryRecord]:
        return self._repo().search(**kwargs)  # type: ignore[arg-type]

    def failed(self) -> list[HistoryRecord]:
        return self._repo().failed()

    def missing_files(self) -> list[HistoryRecord]:
        """Completed downloads whose output file is no longer on disk."""
        completed = self._repo().search(status=JobStatus.COMPLETED, limit=100_000)
        return [r for r in completed if not Path(r.output_path).exists()]

    def stats(self) -> dict[str, int]:
        return self._repo().stats()

    def export(self, records: list[HistoryRecord], path: Path, fmt: str) -> None:
        if fmt == "json":
            path.write_text(json.dumps([r.model_dump(mode="json") for r in records], indent=2))
        elif fmt == "csv":
            with path.open("w", newline="") as f:
                if not records:
                    return
                writer = csv.DictWriter(f, fieldnames=list(records[0].model_dump().keys()))
                writer.writeheader()
                for r in records:
                    writer.writerow(r.model_dump(mode="json"))
        else:
            raise ValueError(f"Unsupported export format: {fmt}")
