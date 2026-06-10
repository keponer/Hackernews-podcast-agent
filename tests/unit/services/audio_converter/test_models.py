"""Unit tests for Audio Converter domain models."""

from src.services.audio_converter.models import CompressedAudio


def test_compressed_audio_model_initialization() -> None:
    """Test that CompressedAudio can be initialized with valid data."""
    audio = CompressedAudio(
        story_id=123,
        title="Test Episode",
        audio_bytes=b"fake-mp3-bytes",
        filename="123-test-episode.mp3",
        format="mp3",
        bitrate="192k",
    )

    assert audio.story_id == 123
    assert audio.title == "Test Episode"
    assert audio.audio_bytes == b"fake-mp3-bytes"
    assert audio.filename == "123-test-episode.mp3"
    assert audio.format == "mp3"
    assert audio.bitrate == "192k"


def test_compressed_audio_model_defaults() -> None:
    """Test default values of CompressedAudio model."""
    audio = CompressedAudio(
        title="Roundup",
        audio_bytes=b"bytes",
        filename="roundup.mp3",
        bitrate="128k",
    )

    assert audio.story_id is None
    assert audio.format == "mp3"


def test_compressed_audio_model_json_serialization() -> None:
    """Test JSON serialization of CompressedAudio with non-utf-8 bytes."""
    import base64

    # Binary sequence containing non-utf-8 bytes (like MP3 frames containing 0xff)
    raw_binary = b"ID3\x04\x00\x00\x00\x00\x00#TXXX\x00\x00\x00\xff"

    audio = CompressedAudio(
        title="Test Episode",
        audio_bytes=raw_binary,
        filename="test.mp3",
        bitrate="128k",
    )

    dumped = audio.model_dump(mode="json")
    assert isinstance(dumped["audio_bytes"], str)
    assert dumped["audio_bytes"] == base64.b64encode(raw_binary).decode("utf-8")

    # Verify that model_validate recovers the exact original bytes
    loaded = CompressedAudio.model_validate(dumped)
    assert loaded.audio_bytes == raw_binary

