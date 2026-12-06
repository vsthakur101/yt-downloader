import csv
from pathlib import Path

import pytest

from ytdl.models import DownloadResult
from ytdl.services.history_service import HistoryService


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "history.db"


def _result(video_id: str = "abc123", success: bool = True) -> DownloadResult:
    return DownloadResult(
        video_id=video_id, title="A video", output_path=Path(f"/tmp/{video_id}.mp4"),
        requested_quality="720p", actual_resolution="720p", success=success,
    )


def test_record_and_is_duplicate(db_path: Path) -> None:
    service = HistoryService(db_path)
    service.record_result(_result(), "https://x", output_format="mp4")

    assert service.is_duplicate("abc123", "720p", "mp4")
    assert not service.is_duplicate("abc123", "1080p", "mp4")
    assert not service.is_duplicate("abc123", "720p", "mp3")
    assert not service.is_duplicate("other-id", "720p", "mp4")


def test_failed_download_is_not_a_duplicate(db_path: Path) -> None:
    service = HistoryService(db_path)
    service.record_result(_result(success=False), "https://x", output_format="mp4")

    assert not service.is_duplicate("abc123", "720p", "mp4")


def test_completed_video_ids(db_path: Path) -> None:
    service = HistoryService(db_path)
    service.record_result(_result("a"), "https://x", output_format="mp4")
    service.record_result(_result("b"), "https://x", output_format="mp4")
    service.record_result(_result("c", success=False), "https://x", output_format="mp4")

    assert service.completed_video_ids("720p", "mp4") == {"a", "b"}


def test_search_and_stats(db_path: Path) -> None:
    service = HistoryService(db_path)
    service.record_result(_result("a"), "https://x", output_format="mp4")
    service.record_result(_result("b", success=False), "https://x", output_format="mp4")

    assert len(service.search()) == 2
    assert len(service.failed()) == 1
    stats = service.stats()
    assert stats["total"] == 2
    assert stats["completed"] == 1
    assert stats["failed"] == 1


def test_export_csv_and_json(tmp_path: Path, db_path: Path) -> None:
    service = HistoryService(db_path)
    service.record_result(_result("a"), "https://x", output_format="mp4")
    records = service.search()

    csv_path = tmp_path / "out.csv"
    service.export(records, csv_path, "csv")
    with csv_path.open() as f:
        rows = list(csv.DictReader(f))
    assert rows[0]["video_id"] == "a"

    json_path = tmp_path / "out.json"
    service.export(records, json_path, "json")
    assert '"video_id": "a"' in json_path.read_text()


def test_export_rejects_unknown_format(tmp_path: Path, db_path: Path) -> None:
    service = HistoryService(db_path)
    with pytest.raises(ValueError, match="Unsupported export format"):
        service.export([], tmp_path / "out.xml", "xml")


def test_missing_files_flags_absent_output_path(tmp_path: Path, db_path: Path) -> None:
    service = HistoryService(db_path)
    present = tmp_path / "present.mp4"
    present.write_bytes(b"x")

    service.record_result(
        DownloadResult(
            video_id="present", title="Present", output_path=present,
            requested_quality="720p", success=True,
        ),
        "https://x", output_format="mp4",
    )
    service.record_result(
        DownloadResult(
            video_id="absent", title="Absent", output_path=tmp_path / "absent.mp4",
            requested_quality="720p", success=True,
        ),
        "https://x", output_format="mp4",
    )

    missing = service.missing_files()
    assert {r.video_id for r in missing} == {"absent"}
