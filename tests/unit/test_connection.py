from pathlib import Path

from ytdl.database.connection import (
    backup_database,
    close_connection,
    get_connection,
    restore_database,
)
from ytdl.database.repositories.queue_repo import QueueRepository
from ytdl.models import QueueJob


def test_backup_then_restore_roundtrip(tmp_path: Path) -> None:
    live_db = tmp_path / "live.db"
    backup_path = tmp_path / "backup.db"

    repo = QueueRepository(get_connection(live_db))
    repo.add(QueueJob(url="https://original", output_dir="/tmp"))
    backup_database(backup_path, live_db)
    close_connection()

    # Mutate the live DB after the backup was taken.
    repo = QueueRepository(get_connection(live_db))
    repo.add(QueueJob(url="https://added-after-backup", output_dir="/tmp"))
    close_connection()

    restore_database(backup_path, live_db)

    urls = {j.url for j in QueueRepository(get_connection(live_db)).list(None)}
    assert urls == {"https://original"}
    close_connection()


def test_backup_creates_destination_directories(tmp_path: Path) -> None:
    live_db = tmp_path / "live.db"
    get_connection(live_db)
    nested_backup = tmp_path / "nested" / "dir" / "backup.db"

    backup_database(nested_backup, live_db)

    assert nested_backup.exists()
    close_connection()
