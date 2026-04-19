"""Unit tests for the mock Audio Converter client."""

from src.services.audio_converter.clients.mock_client import AudioConverterMockClient
from src.services.tts.models import AudioFile


def test_mock_client_compress() -> None:
    """Test that the mock client returns deterministic fake MP3 bytes."""
    client = AudioConverterMockClient()
    wav_file = AudioFile(
        story_id=456,
        title="Mock Story",
        audio_bytes=b"RIFF-WAV-DATA",
        filename="456-mock-story.wav",
    )

    compressed = client.compress(wav_file)

    assert compressed.story_id == 456
    assert compressed.title == "Mock Story"
    assert compressed.filename == "456-mock-story.mp3"
    assert compressed.format == "mp3"
    assert compressed.audio_bytes.startswith(b"ID3")
    assert b"RIFF" in compressed.audio_bytes  # Includes first 10 bytes of source
