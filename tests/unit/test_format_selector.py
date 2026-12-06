from ytdl.core.format_selector import build_format_selector
from ytdl.models import Quality


def test_custom_format_id_takes_precedence() -> None:
    assert build_format_selector(quality=Quality.P1080, format_id="22") == "22"


def test_best_quality() -> None:
    assert build_format_selector(quality=Quality.BEST) == "bv*+ba/b"


def test_worst_quality() -> None:
    assert build_format_selector(quality=Quality.WORST) == "wv*+wa/w"


def test_specific_quality_caps_height_and_falls_back() -> None:
    selector = build_format_selector(quality=Quality.P720)
    assert "height<=720" in selector
    assert selector.endswith("/bv*+ba/b")  # final fallback never fails outright


def test_max_height_with_best() -> None:
    selector = build_format_selector(quality=Quality.BEST, max_height=480)
    assert "height<=480" in selector
