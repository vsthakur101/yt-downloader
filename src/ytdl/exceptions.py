"""Domain exceptions. CLI layer maps these to exit codes."""


class YtdlError(Exception):
    """Base class for all ytdl domain errors."""


class InvalidUrlError(YtdlError):
    pass


class MissingDependencyError(YtdlError):
    pass


class ExtractionError(YtdlError):
    """Video/playlist unavailable, deleted, private or restricted."""


class DownloadFailedError(YtdlError):
    pass


class ConfigError(YtdlError):
    pass


class JobCancelledError(YtdlError):
    """Raised from a progress hook to cooperatively abort an in-flight download."""
