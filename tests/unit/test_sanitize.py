from ytdl.utils.sanitize import sanitize_filename


def test_strips_illegal_characters() -> None:
    assert sanitize_filename('a<b>c:d"e/f\\g|h?i*j') == "a_b_c_d_e_f_g_h_i_j"


def test_path_traversal_is_neutralized() -> None:
    result = sanitize_filename("../../etc/passwd")
    assert "/" not in result
    assert ".." not in result


def test_windows_reserved_name() -> None:
    assert sanitize_filename("CON") != "CON"
    assert sanitize_filename("con.txt") != "con.txt"


def test_preserves_unicode() -> None:
    assert sanitize_filename("日本語のタイトル") == "日本語のタイトル"


def test_trailing_dots_and_spaces_stripped() -> None:
    assert sanitize_filename("title.. ") == "title"


def test_empty_name_gets_placeholder() -> None:
    assert sanitize_filename("") == "untitled"


def test_long_name_truncated() -> None:
    result = sanitize_filename("a" * 300)
    assert len(result) <= 150
