"""Integration tests for the TTS tools.

Requires the local VibeVoice server to be running:
    python scripts/spike_vibevoice.py serve
"""

import pytest

from src.tools.scriptwriter.models import DialogueTurn, PodcastScript, RoundupScript
from src.tools.tts.tools import generate_roundup_audio, generate_story_audio


@pytest.fixture
def run_real_tts(monkeypatch: pytest.MonkeyPatch) -> None:
    """Force the TTS client factory to return the real HTTP client."""
    monkeypatch.setenv("MOCK_TTS_TOOLS", "false")


@pytest.mark.integration
@pytest.mark.usefixtures("run_real_tts")
def test_generate_story_audio_integration() -> None:
    """Test generating audio for a story using the real local TTS server."""
    script = PodcastScript(
        story_id=12345,
        title="Integration Test Story",
        dialogue=[
            DialogueTurn(speaker="Host", text="This is an integration test."),
        ],
    )

    audio = generate_story_audio.invoke({"script": script})

    assert audio.story_id == 12345
    assert audio.title == "Integration Test Story"
    assert audio.filename == "12345-integration-test-story.wav"

    # 3. Valid WAV header check
    assert audio.audio_bytes.startswith(b"RIFF")
    assert b"WAVEfmt" in audio.audio_bytes

    # 4. Content length check (a minimal valid WAV is > 44 bytes,
    # and actual speech will be several kilobytes)
    assert len(audio.audio_bytes) > 2000


@pytest.mark.integration
@pytest.mark.usefixtures("run_real_tts")
def test_generate_roundup_audio_integration() -> None:
    """Test generating audio for a roundup using the real local TTS server."""
    script = RoundupScript(
        dialogue=[
            DialogueTurn(speaker="Host", text="Welcome to the weekly roundup."),
        ],
    )

    audio = generate_roundup_audio.invoke({"script": script})

    assert audio.story_id is None
    assert audio.title == "Weekly Roundup"
    assert audio.filename == "roundup.wav"

    # 3. Valid WAV header check
    assert audio.audio_bytes.startswith(b"RIFF")
    assert b"WAVEfmt" in audio.audio_bytes

    # 4. Content length check
    assert len(audio.audio_bytes) > 2000
