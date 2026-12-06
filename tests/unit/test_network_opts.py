import pytest

from ytdl.utils.network_opts import network_extra_opts, parse_bytes_rate


def test_parse_bytes_rate_suffixes() -> None:
    assert parse_bytes_rate("500K") == 500 * 1024
    assert parse_bytes_rate("5M") == 5 * 1024**2
    assert parse_bytes_rate("1G") == 1024**3
    assert parse_bytes_rate("100") == 100


def test_parse_bytes_rate_case_insensitive_and_decimal() -> None:
    assert parse_bytes_rate("1.5m") == int(1.5 * 1024**2)


def test_parse_bytes_rate_rejects_invalid() -> None:
    with pytest.raises(ValueError, match="Invalid rate limit"):
        parse_bytes_rate("fast")


def test_network_extra_opts_empty_when_unset() -> None:
    assert network_extra_opts(None, None) == {}


def test_network_extra_opts_sets_proxy_and_ratelimit() -> None:
    opts = network_extra_opts("socks5://localhost:1080", "500K")
    assert opts == {"proxy": "socks5://localhost:1080", "ratelimit": 500 * 1024}
