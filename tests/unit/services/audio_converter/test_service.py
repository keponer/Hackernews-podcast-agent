"""Unit tests for the Audio Converter service facade."""

from unittest.mock import MagicMock, patch

from src.services.audio_converter.models import CompressedAudio
from src.services.audio_converter.service import compress_audio
from src.services.tts.models import AudioFile


@patch("src.services.audio_converter.service.get_client")
def test_compress_audio_service(mock_get_client: MagicMock) -> None:
    """Test that the service facade correctly calls the client."""
    mock_client = mock_get_client.return_value
    mock_compressed = CompressedAudio(
        title="Test", audio_bytes=b"123", filename="test.mp3", bitrate="192k"
    )
    mock_client.compress.return_value = mock_compressed

    wav_file = AudioFile(title="Test", audio_bytes=b"wav", filename="test.wav")

    result = compress_audio(wav_file)

    assert result == mock_compressed
    mock_client.compress.assert_called_once_with(wav_file)
