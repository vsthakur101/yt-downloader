import io

from rich.console import Console

from ytdl.ui.progress import PlaylistProgress


def _info(video_id: str, title: str = "V") -> dict:
    return {"info_dict": {"id": video_id, "title": title}}


def _rendered_text(renderable: object) -> str:
    buf = io.StringIO()
    Console(file=buf, width=120).print(renderable)
    return buf.getvalue()


def test_counts_grow_as_items_report() -> None:
    with PlaylistProgress(title="Test Playlist") as p:
        p.hook({**_info("a"), "status": "downloading", "downloaded_bytes": 10, "total_bytes": 100})
        p.hook({**_info("b"), "status": "downloading", "downloaded_bytes": 5, "total_bytes": 50})
        tasks = p._inner.renderable.tasks
        assert len(tasks) == 2

        p.hook({**_info("a"), "status": "finished", "total_bytes": 100})
        assert len(p._finalized) == 1
        assert len(p._failed_keys) == 0

        p.hook({**_info("b"), "status": "error"})
        assert len(p._finalized) == 2
        assert len(p._failed_keys) == 1


def test_render_reflects_completed_and_failed_counts() -> None:
    with PlaylistProgress(title="X") as p:
        p.hook({**_info("a"), "status": "downloading", "downloaded_bytes": 1, "total_bytes": 10})
        p.hook({**_info("a"), "status": "finished", "total_bytes": 10})
        p.hook({**_info("b"), "status": "downloading", "downloaded_bytes": 1, "total_bytes": 10})
        p.hook({**_info("b"), "status": "error"})

        rendered = _rendered_text(p._render())
        assert "Completed: 1" in rendered
        assert "Failed: 1" in rendered
        assert "Total: 2" in rendered
        assert "Active: 0" in rendered


def test_title_appears_in_header() -> None:
    with PlaylistProgress(title="My Playlist") as p:
        assert "My Playlist" in _rendered_text(p._render())


def test_no_title_omits_header_line() -> None:
    with PlaylistProgress() as p:
        rendered = _rendered_text(p._render())
        assert "Playlist:" not in rendered
        assert "Total: 0" in rendered
