from pathlib import Path

from ytdl.cli.commands.clean import _find_temp_files


def test_finds_known_temp_extensions(tmp_path: Path) -> None:
    (tmp_path / "video.mp4.part").write_bytes(b"x")
    (tmp_path / "video.mp4.ytdl").write_bytes(b"x")
    (tmp_path / "merge.temp").write_bytes(b"x")
    (tmp_path / "video.mp4").write_bytes(b"x")  # finished file, not temp
    (tmp_path / "notes.txt").write_bytes(b"x")  # unrelated user file

    found = {p.name for p in _find_temp_files(tmp_path)}
    assert found == {"video.mp4.part", "video.mp4.ytdl", "merge.temp"}


def test_recurses_into_subdirectories(tmp_path: Path) -> None:
    sub = tmp_path / "Videos" / "Playlists"
    sub.mkdir(parents=True)
    (sub / "a.mp4.part").write_bytes(b"x")

    found = _find_temp_files(tmp_path)
    assert len(found) == 1
    assert found[0].name == "a.mp4.part"


def test_missing_directory_returns_empty(tmp_path: Path) -> None:
    assert _find_temp_files(tmp_path / "does-not-exist") == []
