"""Unit tests for the real Audio Converter client."""

from unittest.mock import MagicMock, patch

import pytest

from src.services.audio_converter.clients.real_client import AudioConverterRealClient
from src.services.tts.models import AudioFile


@patch("src.services.audio_converter.clients.real_client.AudioSegment")
def test_real_client_compress_success(mock_audio_segment: MagicMock) -> None:
    """Test successful WAV to MP3 compression with mocked pydub."""
    # Setup mocks
    mock_audio_instance = MagicMock()
    mock_audio_segment.from_wav.return_value = mock_audio_instance

    client = AudioConverterRealClient()
    wav_file = AudioFile(
        story_id=789,
        title="Real Story",
        audio_bytes=b"fake-wav-content",
        filename="789-real-story.wav",
    )

    # Act
    compressed = client.compress(wav_file)

    # Assert
    assert compressed.story_id == 789
    assert compressed.filename == "789-real-story.mp3"
    mock_audio_segment.from_wav.assert_called_once()
    mock_audio_instance.export.assert_called_once()


@patch("src.services.audio_converter.clients.real_client.AudioSegment", None)
def test_real_client_compress_missing_pydub() -> None:
    """Test that it raises ImportError if pydub is missing."""
    client = AudioConverterRealClient()
    wav_file = AudioFile(title="Test", audio_bytes=b"", filename="t.wav")

    with pytest.raises(ImportError, match="pydub is required"):
        client.compress(wav_file)


@patch("src.services.audio_converter.clients.real_client.AudioSegment")
def test_real_client_compress_failure(mock_audio_segment: MagicMock) -> None:
    """Test handling of conversion failures."""
    mock_audio_segment.from_wav.side_effect = Exception("FFmpeg error")

    client = AudioConverterRealClient()
    wav_file = AudioFile(title="Test", audio_bytes=b"abc", filename="t.wav")

    with pytest.raises(RuntimeError, match="Audio compression failed"):
        client.compress(wav_file)
