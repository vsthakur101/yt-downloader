"""Domain models shared across the application."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel


class Quality(StrEnum):
    P144 = "144p"
    P240 = "240p"
    P360 = "360p"
    P480 = "480p"
    P720 = "720p"
    P1080 = "1080p"
    P1440 = "1440p"
    P2160 = "2160p"
    P4320 = "4320p"
    BEST = "best"
    WORST = "worst"

    @property
    def height(self) -> int | None:
        return _QUALITY_HEIGHTS.get(self)


_QUALITY_HEIGHTS: dict[Quality, int] = {
    Quality.P144: 144,
    Quality.P240: 240,
    Quality.P360: 360,
    Quality.P480: 480,
    Quality.P720: 720,
    Quality.P1080: 1080,
    Quality.P1440: 1440,
    Quality.P2160: 2160,
    Quality.P4320: 4320,
}


class Chapter(BaseModel):
    title: str
    start_time: float
    end_time: float


class SubtitleTrack(BaseModel):
    language: str
    is_automatic: bool
    formats: list[str]


class VideoInfo(BaseModel):
    id: str
    title: str
    channel: str | None = None
    channel_id: str | None = None
    duration: float | None = None
    upload_date: str | None = None
    view_count: int | None = None
    description: str | None = None
    thumbnail: str | None = None
    webpage_url: str
    is_playlist: bool = False
    playlist_count: int | None = None
    categories: list[str] = []
    tags: list[str] = []
    chapters: list[Chapter] = []
    subtitles: list[SubtitleTrack] = []
    resolution: str | None = None
    fps: int | None = None
    vcodec: str | None = None
    acodec: str | None = None


class DownloadResult(BaseModel):
    video_id: str
    title: str
    output_path: Path
    requested_quality: str
    actual_resolution: str | None = None
    file_size: int | None = None
    success: bool
    error: str | None = None


class JobStatus(StrEnum):
    PENDING = "pending"
    QUEUED = "queued"
    DOWNLOADING = "downloading"
    PAUSED = "paused"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"


class MediaKind(StrEnum):
    VIDEO = "video"
    AUDIO = "audio"
    PLAYLIST = "playlist"


class QueueJob(BaseModel):
    id: int | None = None
    url: str
    kind: MediaKind = MediaKind.VIDEO
    quality: str = Quality.BEST.value
    output_dir: str
    status: JobStatus = JobStatus.PENDING
    priority: int = 0
    retry_count: int = 0
    max_retries: int = 3
    error: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class SearchResult(BaseModel):
    id: str
    title: str
    url: str
    channel: str | None = None
    duration: float | None = None
    upload_date: str | None = None
    view_count: int | None = None


class HistoryRecord(BaseModel):
    id: int | None = None
    job_id: int | None = None
    video_id: str
    playlist_id: str | None = None
    source_url: str
    title: str
    selected_quality: str
    actual_quality: str | None = None
    output_format: str
    output_path: str
    file_size: int | None = None
    status: JobStatus
    created_at: datetime
    completed_at: datetime | None = None
    retry_count: int = 0
    error: str | None = None
    profile: str | None = None
