"""Unit tests for the TTSRealClient."""

from unittest.mock import MagicMock, patch

from src.config.tts_settings import tts_settings
from src.services.tts.clients.real_client import TTSRealClient


@patch("src.services.tts.clients.real_client.OpenAI")
@patch("src.services.tts.clients.real_client.httpx.Client")
def test_tts_real_client_initialization(
    mock_httpx_client: MagicMock, mock_openai: MagicMock
) -> None:
    """Test that TTSRealClient initializes OpenAI client with correct timeout."""
    # Reset any previous calls
    mock_openai.reset_mock()
    mock_httpx_client.reset_mock()

    TTSRealClient()

    # Check httpx.Client call
    mock_httpx_client.assert_called_once_with(timeout=tts_settings.TTS_TIMEOUT)

    # Check OpenAI call
    mock_openai.assert_called_once()
    kwargs = mock_openai.call_args.kwargs
    assert kwargs["timeout"] == tts_settings.TTS_TIMEOUT
    assert kwargs["base_url"] == tts_settings.TTS_ENDPOINT
