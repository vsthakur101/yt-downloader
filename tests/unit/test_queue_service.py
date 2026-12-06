import threading
from pathlib import Path

import pytest

from ytdl.exceptions import DownloadFailedError
from ytdl.models import DownloadResult, JobStatus
from ytdl.services.queue_service import QueueService, _cancel_aware_hook


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    # A real file, not ":memory:": worker threads each open their own
    # connection to it, which an in-memory DB cannot share across threads.
    return tmp_path / "queue.db"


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


def test_add_deduplicates_pending(db_path: Path) -> None:
    service = QueueService(db_path, downloader=_FakeDownloader())
    j1 = service.add("https://x")
    j2 = service.add("https://x")
    assert j1.id == j2.id


def test_start_completes_job(db_path: Path) -> None:
    downloader = _FakeDownloader()
    service = QueueService(db_path, downloader=downloader)
    service.add("https://x")
    service.start(max_workers=2)
    jobs = service.list()
    assert jobs[0].status == JobStatus.COMPLETED
    assert downloader.calls == 1


def test_start_retries_then_fails(db_path: Path) -> None:
    downloader = _FakeDownloader(fail=True)
    service = QueueService(db_path, downloader=downloader)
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


def test_pause_of_pending_job_marks_paused(db_path: Path) -> None:
    service = QueueService(db_path, downloader=_FakeDownloader())
    job = service.add("https://x")
    service.pause(job.id)  # type: ignore[arg-type]
    assert service.list()[0].status == JobStatus.PAUSED


def test_retry_requeues_failed_job(db_path: Path) -> None:
    downloader = _FakeDownloader(fail=True)
    service = QueueService(db_path, downloader=downloader)
    job = service.add("https://x")
    for _ in range(job.max_retries + 1):
        service.start(max_workers=1)
    service.retry(job.id)  # type: ignore[arg-type]
    assert service.list()[0].status == JobStatus.PENDING
