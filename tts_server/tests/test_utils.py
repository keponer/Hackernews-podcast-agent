"""Unit tests for the helper utilities in the TTS server."""

import numpy as np

from tts_server.utils import (
    chunk_text,
    concatenate_audio,
    create_silence,
    parse_input_text,
)


def test_chunk_text() -> None:
    """Verify text chunking splits correctly and excludes empty lines."""
    input_text = "  Hello world. \n\n  This is line 2.  \n \n"
    chunks = chunk_text(input_text)
    assert chunks == ["Hello world.", "This is line 2."]


def test_parse_input_text_plain_text() -> None:
    """Verify parsing fallback logic for plain text input."""
    input_text = "First paragraph\nSecond paragraph"
    segments = parse_input_text(input_text)
    assert len(segments) == 2
    assert segments[0] == {"text": "First paragraph", "pause_ms": 700}
    assert segments[1] == {"text": "Second paragraph", "pause_ms": 700}


def test_parse_input_text_valid_json() -> None:
    """Verify parsing logic for valid JSON dialogue script."""
    json_input = """
    {
        "dialogue": [
            {"text": "Hello guest", "pause_ms": 500},
            {"text": "Hi host", "pause_ms": 1000}
        ]
    }
    """
    segments = parse_input_text(json_input)
    assert len(segments) == 2
    assert segments[0] == {"text": "Hello guest", "pause_ms": 500}
    assert segments[1] == {"text": "Hi host", "pause_ms": 1000}


def test_parse_input_text_invalid_json_fallback() -> None:
    """Verify parsing invalid JSON falls back to plain text."""
    invalid_json = '{"dialogue": [{"text": "Hello"'
    segments = parse_input_text(invalid_json)
    assert len(segments) == 1
    assert segments[0]["text"] == invalid_json
    assert segments[0]["pause_ms"] == 700


def test_create_silence() -> None:
    """Verify silence generation creates arrays of the correct duration."""
    sr = 16000
    silence = create_silence(duration_ms=500, sample_rate=sr)
    assert isinstance(silence, np.ndarray)
    assert len(silence) == 8000  # 16000 * 0.5s
    assert np.all(silence == 0.0)

    # Empty cases
    assert len(create_silence(-100, sr)) == 0
    assert len(create_silence(500, 0)) == 0


def test_concatenate_audio() -> None:
    """Verify concatenation combines multiple audio arrays."""
    a = np.array([1.0, 2.0], dtype=np.float32)
    b = np.array([3.0, 4.0, 5.0], dtype=np.float32)
    concatenated = concatenate_audio([a, b])
    assert np.array_equal(
        concatenated, np.array([1.0, 2.0, 3.0, 4.0, 5.0], dtype=np.float32)
    )

    # Empty cases
    assert len(concatenate_audio([])) == 0
