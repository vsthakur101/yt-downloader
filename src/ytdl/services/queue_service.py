"""Persistent download queue: bounded concurrent workers, cooperative
pause/cancel, and automatic retry with status tracking backed by SQLite.

Like HistoryService, opens a thread-local connection per call rather than
holding one connection shared across worker threads.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from ytdl.core.downloader import DEFAULT_OUTPUT_DIR, Downloader
from ytdl.database.connection import DEFAULT_DB_PATH, get_connection
from ytdl.database.repositories.queue_repo import QueueRepository
from ytdl.exceptions import JobCancelledError, YtdlError
from ytdl.models import JobStatus, MediaKind, Quality, QueueJob
from ytdl.services.history_service import HistoryService

ProgressHook = Callable[[dict[str, Any]], None]


def _cancel_aware_hook(event: threading.Event, inner: ProgressHook | None) -> ProgressHook:
    def hook(d: dict[str, Any]) -> None:
        if event.is_set():
            raise JobCancelledError("Job was paused or cancelled")
        if inner is not None:
            inner(d)

    return hook


class QueueService:
    def __init__(
        self, db_path: Path = DEFAULT_DB_PATH, downloader: Downloader | None = None,
    ) -> None:
        self._db_path = db_path
        self._history = HistoryService(db_path)
        self._downloader = downloader or Downloader()
        self._cancel_events: dict[int, threading.Event] = {}
        self._lock = threading.Lock()

    def _repo(self) -> QueueRepository:
        return QueueRepository(get_connection(self._db_path))

    def add(
        self,
        url: str,
        kind: MediaKind = MediaKind.VIDEO,
        quality: Quality = Quality.BEST,
        output_dir: Path = DEFAULT_OUTPUT_DIR,
    ) -> QueueJob:
        repo = self._repo()
        existing = repo.find_duplicate_pending(url)
        if existing is not None:
            return existing
        return repo.add(
            QueueJob(url=url, kind=kind, quality=quality.value, output_dir=str(output_dir)),
        )

    def list(self, status: JobStatus | None = None) -> list[QueueJob]:
        return self._repo().list(status)

    def cancel(self, job_id: int) -> None:
        with self._lock:
            event = self._cancel_events.get(job_id)
        if event is not None:
            event.set()  # in-flight: worker will observe this and stop
        repo = self._repo()
        job = repo.get(job_id)
        if job.status in (JobStatus.PENDING, JobStatus.QUEUED):
            repo.update_status(job_id, JobStatus.CANCELLED)

    def pause(self, job_id: int) -> None:
        with self._lock:
            event = self._cancel_events.get(job_id)
        if event is not None:
            event.set()  # worker marks it PAUSED only once it actually stops
            return
        repo = self._repo()
        job = repo.get(job_id)
        if job.status in (JobStatus.PENDING, JobStatus.QUEUED):
            repo.update_status(job_id, JobStatus.PAUSED)

    def resume(self, job_id: int) -> None:
        repo = self._repo()
        job = repo.get(job_id)
        if job.status == JobStatus.PAUSED:
            repo.update_status(job_id, JobStatus.PENDING)

    def retry(self, job_id: int) -> None:
        self._repo().update_status(job_id, JobStatus.PENDING, error=None)

    def remove(self, job_id: int) -> None:
        self._repo().delete(job_id)

    def start(self, max_workers: int = 3, progress_hook: ProgressHook | None = None) -> None:
        repo = self._repo()
        jobs = repo.list(JobStatus.PENDING) + repo.list(JobStatus.QUEUED)
        if not jobs:
            return
        with ThreadPoolExecutor(max_workers=max(1, max_workers)) as pool:
            futures = {pool.submit(self._run_job, job, progress_hook): job for job in jobs}
            for future in as_completed(futures):
                future.result()  # worker already converts errors into job status

    def _run_job(self, job: QueueJob, progress_hook: ProgressHook | None) -> None:
        assert job.id is not None
        repo = self._repo()  # fresh connection: this runs on a worker thread
        event = threading.Event()
        with self._lock:
            self._cancel_events[job.id] = event
        repo.update_status(job.id, JobStatus.DOWNLOADING)
        hook = _cancel_aware_hook(event, progress_hook)
        try:
            output_dir = Path(job.output_dir)
            quality = Quality(job.quality)
            if job.kind == MediaKind.AUDIO:
                result = self._downloader.download_audio(
                    job.url, output_dir=output_dir, progress_hook=hook,
                )
            elif job.kind == MediaKind.PLAYLIST:
                results = self._downloader.download_playlist(
                    job.url, quality=quality, output_dir=output_dir, progress_hook=hook,
                )
                for r in results:
                    self._history.record_result(r, job.url, output_format="mp4", job=job)
                repo.update_status(job.id, JobStatus.COMPLETED)
                return
            else:
                result = self._downloader.download_video(
                    job.url, quality=quality, output_dir=output_dir, progress_hook=hook,
                )
            self._history.record_result(
                result, job.url, output_format=result.output_path.suffix.lstrip("."), job=job,
            )
            repo.update_status(job.id, JobStatus.COMPLETED)
        except JobCancelledError:
            repo.update_status(job.id, JobStatus.PAUSED)
        except YtdlError as exc:
            if job.retry_count < job.max_retries:
                repo.increment_retry(job.id)
                repo.update_status(job.id, JobStatus.PENDING, error=str(exc))
            else:
                repo.update_status(job.id, JobStatus.FAILED, error=str(exc))
        finally:
            with self._lock:
                self._cancel_events.pop(job.id, None)
