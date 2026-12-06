"""Minimal WebVTT parser: just enough to turn captions into a transcript."""

from __future__ import annotations

import re
from dataclasses import dataclass

_TIME_RE = re.compile(
    r"(\d{2}):(\d{2}):(\d{2})[.,](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[.,](\d{3})",
)
_TAG_RE = re.compile(r"<[^>]+>")


@dataclass
class TranscriptSegment:
    start: float
    end: float
    text: str


def _timestamp_to_seconds(h: str, m: str, s: str, ms: str) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


def parse_vtt(content: str) -> list[TranscriptSegment]:
    segments: list[TranscriptSegment] = []
    lines = content.splitlines()
    i = 0
    while i < len(lines):
        match = _TIME_RE.search(lines[i])
        if match:
            start = _timestamp_to_seconds(*match.groups()[:4])
            end = _timestamp_to_seconds(*match.groups()[4:])
            text_lines = []
            i += 1
            while i < len(lines) and lines[i].strip():
                text_lines.append(_TAG_RE.sub("", lines[i]).strip())
                i += 1
            text = " ".join(t for t in text_lines if t)
            if text and (not segments or segments[-1].text != text):
                segments.append(TranscriptSegment(start=start, end=end, text=text))
        else:
            i += 1
    return segments


def transcript_to_text(segments: list[TranscriptSegment], with_timestamps: bool) -> str:
    lines = []
    for seg in segments:
        if with_timestamps:
            lines.append(f"[{seg.start:.1f}s] {seg.text}")
        else:
            lines.append(seg.text)
    return "\n".join(lines)
