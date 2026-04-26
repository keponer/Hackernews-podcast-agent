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


@patch("src.services.tts.clients.real_client.OpenAI")
@patch("src.services.tts.clients.real_client.httpx.Client")
def test_format_script_text(
    _mock_httpx_client: MagicMock, _mock_openai: MagicMock
) -> None:
    """Test that _format_script_text handles model-specific formatting."""
    from src.services.scriptwriter.models import DialogueTurn, PodcastScript

    client = TTSRealClient()
    script = PodcastScript(
        story_id=123,
        title="Test Story",
        dialogue=[
            DialogueTurn(speaker="Alice", text="Hello world"),
            DialogueTurn(speaker="Bob", text="Hi Alice"),
        ],
    )

    # 1. Test standard formatting (VibeVoice)
    with patch("src.services.tts.clients.real_client.tts_settings") as mock_settings:
        mock_settings.TTS_MODEL = "vibevoice-1.5b"
        formatted = client._format_script_text(script)
        assert formatted == "Alice: Hello world\n\nBob: Hi Alice"

    # 2. Test Qwen3-TTS formatting (No speakers)
    with patch("src.services.tts.clients.real_client.tts_settings") as mock_settings:
        mock_settings.TTS_MODEL = "Qwen3-TTS-12Hz-1.7B-CustomVoice"
        formatted = client._format_script_text(script)
        assert formatted == "Hello world\n\nHi Alice"
