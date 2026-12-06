import pytest

from ytdl.core.playlist_manager import parse_items_spec


def test_single_range() -> None:
    assert parse_items_spec("1-5") == [1, 2, 3, 4, 5]


def test_mixed_ranges_and_singles() -> None:
    assert parse_items_spec("1-5,8,12") == [1, 2, 3, 4, 5, 8, 12]


def test_dedupes_preserving_order() -> None:
    assert parse_items_spec("1-3,2,3,4") == [1, 2, 3, 4]


def test_invalid_range_raises() -> None:
    with pytest.raises(ValueError):
        parse_items_spec("5-1")


def test_empty_segments_ignored() -> None:
    assert parse_items_spec("1,,3") == [1, 3]
