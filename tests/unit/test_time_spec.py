import pytest

from ytdl.utils.time_spec import parse_timestamp


def test_hh_mm_ss() -> None:
    assert parse_timestamp("00:01:30") == 90.0


def test_mm_ss() -> None:
    assert parse_timestamp("01:30") == 90.0


def test_bare_seconds() -> None:
    assert parse_timestamp("45") == 45.0


def test_fractional_seconds() -> None:
    assert parse_timestamp("00:00:01.5") == 1.5


def test_invalid_raises() -> None:
    with pytest.raises(ValueError):
        parse_timestamp("1:2:3:4")
