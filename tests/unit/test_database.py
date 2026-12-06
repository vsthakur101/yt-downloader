import sqlite3
from datetime import UTC, datetime

import pytest

from ytdl.database.migrations import apply_migrations
from ytdl.database.repositories.history_repo import HistoryRepository
from ytdl.database.repositories.queue_repo import QueueRepository
from ytdl.models import HistoryRecord, JobStatus, QueueJob


@pytest.fixture
def conn() -> sqlite3.Connection:
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    apply_migrations(c)
    return c


def test_migrations_create_tables(conn: sqlite3.Connection) -> None:
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"queue_jobs", "download_history"} <= tables


def test_migrations_are_idempotent(conn: sqlite3.Connection) -> None:
    apply_migrations(conn)  # should not raise or duplicate tables
    apply_migrations(conn)


def test_queue_repo_add_and_get(conn: sqlite3.Connection) -> None:
    repo = QueueRepository(conn)
    job = repo.add(QueueJob(url="https://x", output_dir="/tmp"))
    assert job.id is not None
    assert repo.get(job.id).url == "https://x"


def test_queue_repo_list_filters_by_status(conn: sqlite3.Connection) -> None:
    repo = QueueRepository(conn)
    j1 = repo.add(QueueJob(url="https://a", output_dir="/tmp"))
    repo.add(QueueJob(url="https://b", output_dir="/tmp"))
    repo.update_status(j1.id, JobStatus.COMPLETED)  # type: ignore[arg-type]
    assert len(repo.list(JobStatus.COMPLETED)) == 1
    assert len(repo.list(JobStatus.PENDING)) == 1


def test_queue_repo_duplicate_detection(conn: sqlite3.Connection) -> None:
    repo = QueueRepository(conn)
    repo.add(QueueJob(url="https://dup", output_dir="/tmp"))
    assert repo.find_duplicate_pending("https://dup") is not None
    assert repo.find_duplicate_pending("https://other") is None


def test_queue_repo_increment_retry(conn: sqlite3.Connection) -> None:
    repo = QueueRepository(conn)
    job = repo.add(QueueJob(url="https://x", output_dir="/tmp"))
    repo.increment_retry(job.id)  # type: ignore[arg-type]
    assert repo.get(job.id).retry_count == 1  # type: ignore[arg-type]


def _record(video_id: str = "abc", quality: str = "best", fmt: str = "mp4") -> HistoryRecord:
    return HistoryRecord(
        video_id=video_id, source_url="https://x", title="T", selected_quality=quality,
        output_format=fmt, output_path="/tmp/x.mp4", status=JobStatus.COMPLETED,
        created_at=datetime.now(UTC),
    )


def test_history_repo_add_and_search(conn: sqlite3.Connection) -> None:
    repo = HistoryRepository(conn)
    repo.add(_record())
    assert len(repo.search(query="nonexistent-title")) == 0
    assert len(repo.search(query="T")) == 1
    assert len(repo.search()) == 1


def test_history_repo_duplicate_detection_is_quality_aware(conn: sqlite3.Connection) -> None:
    repo = HistoryRepository(conn)
    repo.add(_record(quality="720p", fmt="mp4"))
    assert repo.find_duplicate("abc", "720p", "mp4") is not None
    assert repo.find_duplicate("abc", "1080p", "mp4") is None
    assert repo.find_duplicate("abc", "720p", "mp3") is None


def test_history_repo_stats(conn: sqlite3.Connection) -> None:
    repo = HistoryRepository(conn)
    repo.add(_record())
    stats = repo.stats()
    assert stats["total"] == 1
    assert stats["completed"] == 1
