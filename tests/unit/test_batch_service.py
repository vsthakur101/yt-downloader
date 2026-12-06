from pathlib import Path

from ytdl.services.batch_service import load_urls

VALID = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
VALID2 = "https://youtu.be/jNQXAC9IVRw"


def test_load_from_txt(tmp_path: Path) -> None:
    path = tmp_path / "urls.txt"
    path.write_text(f"{VALID}\nnot a url\n{VALID}\n{VALID2}\n")
    valid, invalid = load_urls(path)
    assert valid == [VALID, VALID2]
    assert invalid == ["not a url"]


def test_load_from_csv(tmp_path: Path) -> None:
    path = tmp_path / "urls.csv"
    path.write_text(f"{VALID}\n{VALID2}\n")
    valid, invalid = load_urls(path)
    assert valid == [VALID, VALID2]
    assert invalid == []


def test_load_from_json_list(tmp_path: Path) -> None:
    path = tmp_path / "urls.json"
    path.write_text(f'["{VALID}", "{VALID2}"]')
    valid, _ = load_urls(path)
    assert valid == [VALID, VALID2]


def test_load_from_json_object(tmp_path: Path) -> None:
    path = tmp_path / "urls.json"
    path.write_text(f'{{"urls": ["{VALID}"]}}')
    valid, _ = load_urls(path)
    assert valid == [VALID]


def test_empty_lines_ignored(tmp_path: Path) -> None:
    path = tmp_path / "urls.txt"
    path.write_text(f"\n{VALID}\n\n")
    valid, invalid = load_urls(path)
    assert valid == [VALID]
    assert invalid == []
