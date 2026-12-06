import logging

from ytdl.config.models import LoggingConfig
from ytdl.core.logging_setup import LOGGER_NAME, configure_logging, redact_url


def test_redact_url_strips_sensitive_params() -> None:
    url = "https://example.com/video?id=abc&token=secret123"
    redacted = redact_url(url)
    assert "secret123" not in redacted
    assert "id=abc" in redacted


def test_redact_url_leaves_plain_urls_unchanged() -> None:
    url = "https://www.youtube.com/watch?v=jNQXAC9IVRw"
    assert redact_url(url) == url


def test_configure_logging_file_handler(tmp_path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr("ytdl.core.logging_setup.LOG_DIR", str(tmp_path))
    configure_logging(LoggingConfig(level="DEBUG", save_to_file=True))
    logger = logging.getLogger(LOGGER_NAME)
    assert logger.level == logging.DEBUG
    assert any(isinstance(h, logging.FileHandler) for h in logger.handlers)
    logger.info("hello")
    for h in logger.handlers:
        h.flush()
    assert (tmp_path / "ytdl.log").exists()


def test_configure_logging_without_file_uses_null_handler() -> None:
    configure_logging(LoggingConfig(level="WARNING", save_to_file=False))
    logger = logging.getLogger(LOGGER_NAME)
    assert any(isinstance(h, logging.NullHandler) for h in logger.handlers)
    assert not any(isinstance(h, logging.FileHandler) for h in logger.handlers)


def test_configure_logging_is_idempotent_no_duplicate_handlers(tmp_path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr("ytdl.core.logging_setup.LOG_DIR", str(tmp_path))
    configure_logging(LoggingConfig(level="INFO", save_to_file=True))
    configure_logging(LoggingConfig(level="INFO", save_to_file=True))
    logger = logging.getLogger(LOGGER_NAME)
    assert len(logger.handlers) == 1
