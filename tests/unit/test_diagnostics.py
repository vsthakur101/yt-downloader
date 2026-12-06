from ytdl.core.diagnostics import run_diagnostics


def test_runs_without_network_by_default() -> None:
    checks = run_diagnostics()
    names = {c.name for c in checks}
    assert "Network connectivity" not in names
    assert "Operating system" in names
    assert "Application version" in names
    assert "Configuration" in names
    assert "Output directory permissions" in names
    assert "Disk space" in names
    assert "Database" in names
    assert "yt-dlp-ejs" in names


def test_network_check_is_opt_in() -> None:
    checks = run_diagnostics(check_network=True)
    names = {c.name for c in checks}
    assert "Network connectivity" in names


def test_python_check_passes_on_current_interpreter() -> None:
    checks = run_diagnostics()
    python_check = next(c for c in checks if c.name == "Python")
    assert python_check.passed


def test_optional_checks_are_marked_optional_in_detail_when_missing() -> None:
    checks = run_diagnostics()
    ejs_check = next(c for c in checks if c.name == "yt-dlp-ejs")
    if not ejs_check.passed:
        assert "optional" in ejs_check.detail
