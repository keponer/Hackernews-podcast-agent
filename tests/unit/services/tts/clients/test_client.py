"""Unit tests for the TTS client factory and mock client features."""

from unittest.mock import patch

from src.config.tts_settings import tts_settings
from src.services.scriptwriter.models import DialogueTurn, PodcastScript, RoundupScript
from src.services.tts.clients.client import get_client
from src.services.tts.clients.mock_client import TTSMockClient
from src.services.tts.clients.real_client import TTSRealClient


@patch.object(tts_settings, "MOCK_TTS_SERVICES", True)
def test_get_client_returns_mock() -> None:
    """Test get_client returns mock client when MOCK_TTS_SERVICES is true."""
    client = get_client()
    assert isinstance(client, TTSMockClient)


@patch.object(tts_settings, "MOCK_TTS_SERVICES", False)
def test_get_client_returns_real() -> None:
    """Test get_client returns real client when MOCK_TTS_SERVICES is false."""
    client = get_client()
    assert isinstance(client, TTSRealClient)


def test_mock_client_generate_story_audio() -> None:
    """Test the mock client returns deterministic valid WAV bytes for a story script."""
    client = TTSMockClient()
    script = PodcastScript(
        story_id=999,
        title="Test Story",
        dialogue=[DialogueTurn(speaker="Host", text="Hello")],
    )

    audio = client.generate_audio(script, title="Test Story")

    assert audio.story_id == 999
    assert audio.title == "Test Story"
    assert audio.filename == "999-test-story.wav"
    assert audio.audio_bytes.startswith(b"RIFF")


def test_mock_client_generate_roundup_audio() -> None:
    """Test the mock client returns deterministic valid WAV bytes for a roundup."""
    client = TTSMockClient()
    script = RoundupScript(
        dialogue=[DialogueTurn(speaker="Host", text="Hello")],
    )

    audio = client.generate_audio(script, title="Weekly Roundup")

    assert audio.story_id is None
    assert audio.title == "Weekly Roundup"
    assert audio.filename == "roundup.wav"
    assert len(audio.audio_bytes) > 0
