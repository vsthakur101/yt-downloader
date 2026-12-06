from ytdl.core.update_check import detect_install_method, update_command_for


def test_detects_pipx() -> None:
    assert detect_install_method("/Users/me/.local/pipx/venvs/ytdl/bin/python") == "pipx"


def test_detects_uv_tool() -> None:
    assert detect_install_method("/Users/me/.local/share/uv/tools/ytdl/bin/python") == "uv-tool"


def test_detects_homebrew() -> None:
    assert detect_install_method("/opt/homebrew/Cellar/ytdl/0.1.0/bin/python") == "homebrew"


def test_detects_source_checkout() -> None:
    assert detect_install_method(__file__) == "source"


def test_falls_back_to_pip() -> None:
    assert detect_install_method("/usr/bin/python3") == "pip"


def test_update_command_for_known_methods() -> None:
    assert "pipx" in update_command_for("pipx")
    assert "uv tool" in update_command_for("uv-tool")
    assert "brew" in update_command_for("homebrew")
    assert "git pull" in update_command_for("source")
    assert "pip install" in update_command_for("pip")
