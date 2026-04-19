"""Unit tests for the TTS service functions."""

from unittest.mock import Mock, patch

from src.services.scriptwriter.models import DialogueTurn, PodcastScript, RoundupScript
from src.services.tts.models import AudioFile
from src.services.tts.service import generate_roundup_audio, generate_story_audio


@patch("src.services.tts.service.get_client")
def test_generate_story_audio_dispatch(mock_get_client: Mock) -> None:
    """Test generating audio for a single story dispatches correctly."""
    mock_client = Mock()
    mock_audio = AudioFile(
        story_id=123,
        title="Test Story",
        audio_bytes=b"wavdata",
        filename="123-test-story.wav",
    )
    mock_client.generate_audio.return_value = mock_audio
    mock_get_client.return_value = mock_client

    script = PodcastScript(
        story_id=123,
        title="Test Story",
        dialogue=[DialogueTurn(speaker="Host", text="Hello")],
    )

    result = generate_story_audio(script=script)

    mock_client.generate_audio.assert_called_once_with(script, title="Test Story")
    assert result == mock_audio


@patch("src.services.tts.service.get_client")
def test_generate_roundup_audio_dispatch(mock_get_client: Mock) -> None:
    """Test generating audio for a weekly roundup dispatches correctly."""
    mock_client = Mock()
    mock_audio = AudioFile(
        story_id=None,
        title="Weekly Roundup",
        audio_bytes=b"wavdata",
        filename="roundup.wav",
    )
    mock_client.generate_audio.return_value = mock_audio
    mock_get_client.return_value = mock_client

    script = RoundupScript(
        dialogue=[DialogueTurn(speaker="Host", text="Hello")],
    )

    result = generate_roundup_audio(script=script)

    mock_client.generate_audio.assert_called_once_with(script, title="Weekly Roundup")
    assert result == mock_audio
