import sqlite3
import threading

import pytest

from ytdl.database.migrations import apply_migrations
from ytdl.exceptions import DownloadFailedError
from ytdl.models import DownloadResult, JobStatus
from ytdl.services.queue_service import QueueService, _cancel_aware_hook


@pytest.fixture
def conn() -> sqlite3.Connection:
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    apply_migrations(c)
    return c


class _FakeDownloader:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.calls = 0

    def download_video(self, url: str, **kwargs: object) -> DownloadResult:
        self.calls += 1
        if self.fail:
            raise DownloadFailedError("network error")
        hook = kwargs.get("progress_hook")
        if hook:
            hook({"status": "downloading", "downloaded_bytes": 1, "total_bytes": 1})
        return DownloadResult(
            video_id="abc", title="T", output_path="/tmp/t.mp4",  # type: ignore[arg-type]
            requested_quality="best", success=True,
        )

    def download_audio(self, *a: object, **k: object) -> DownloadResult:
        return self.download_video(*a, **k)  # type: ignore[arg-type]

    def download_playlist(self, *a: object, **k: object) -> list[DownloadResult]:
        return [self.download_video(*a, **k)]  # type: ignore[arg-type]


def test_add_deduplicates_pending(conn: sqlite3.Connection) -> None:
    service = QueueService(conn, downloader=_FakeDownloader())
    j1 = service.add("https://x")
    j2 = service.add("https://x")
    assert j1.id == j2.id


def test_start_completes_job(conn: sqlite3.Connection) -> None:
    downloader = _FakeDownloader()
    service = QueueService(conn, downloader=downloader)
    service.add("https://x")
    service.start(max_workers=2)
    jobs = service.list()
    assert jobs[0].status == JobStatus.COMPLETED
    assert downloader.calls == 1


def test_start_retries_then_fails(conn: sqlite3.Connection) -> None:
    downloader = _FakeDownloader(fail=True)
    service = QueueService(conn, downloader=downloader)
    job = service.add("https://x")
    assert job.id is not None
    for _ in range(job.max_retries + 1):
        service.start(max_workers=1)
    jobs = service.list()
    assert jobs[0].status == JobStatus.FAILED
    assert jobs[0].retry_count == job.max_retries


def test_cancel_aware_hook_raises_when_event_set() -> None:
    event = threading.Event()
    event.set()
    hook = _cancel_aware_hook(event, None)
    with pytest.raises(Exception, match="paused or cancelled"):
        hook({"status": "downloading"})


def test_pause_of_pending_job_marks_paused(conn: sqlite3.Connection) -> None:
    service = QueueService(conn, downloader=_FakeDownloader())
    job = service.add("https://x")
    service.pause(job.id)  # type: ignore[arg-type]
    assert service.list()[0].status == JobStatus.PAUSED


def test_retry_requeues_failed_job(conn: sqlite3.Connection) -> None:
    downloader = _FakeDownloader(fail=True)
    service = QueueService(conn, downloader=downloader)
    job = service.add("https://x")
    for _ in range(job.max_retries + 1):
        service.start(max_workers=1)
    service.retry(job.id)  # type: ignore[arg-type]
    assert service.list()[0].status == JobStatus.PENDING
