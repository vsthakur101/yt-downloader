from ytdl.utils.vtt import parse_vtt, transcript_to_text

SAMPLE_VTT = """WEBVTT

00:00:00.000 --> 00:00:02.000
Hello there

00:00:02.000 --> 00:00:04.000
<c>How are you</c> doing

00:00:04.000 --> 00:00:06.000
How are you doing
"""


def test_parses_cues() -> None:
    segments = parse_vtt(SAMPLE_VTT)
    assert len(segments) == 2  # consecutive duplicate "How are you doing" collapsed
    assert segments[0].text == "Hello there"
    assert segments[0].start == 0.0
    assert segments[0].end == 2.0


def test_strips_tags() -> None:
    segments = parse_vtt(SAMPLE_VTT)
    assert segments[1].text == "How are you doing"


def test_transcript_to_text_plain() -> None:
    segments = parse_vtt(SAMPLE_VTT)
    text = transcript_to_text(segments, with_timestamps=False)
    assert text == "Hello there\nHow are you doing"


def test_transcript_to_text_with_timestamps() -> None:
    segments = parse_vtt(SAMPLE_VTT)
    text = transcript_to_text(segments, with_timestamps=True)
    assert text.startswith("[0.0s] Hello there")


def test_empty_input() -> None:
    assert parse_vtt("") == []
