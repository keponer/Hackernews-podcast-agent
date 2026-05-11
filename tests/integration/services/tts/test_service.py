import os

import pytest

from src.services.scriptwriter.models import DialogueTurn, PodcastScript, RoundupScript
from src.services.tts.service import generate_roundup_audio, generate_story_audio

_RUN_TTS_TESTS = os.getenv("RUN_LLM_INTEGRATION_TESTS", "false").lower() == "true"
_SKIP_REASON = (
    "Real TTS integration tests are disabled. "
    "Set RUN_LLM_INTEGRATION_TESTS=true to enable them."
)


@pytest.mark.integration
@pytest.mark.skipif(not _RUN_TTS_TESTS, reason=_SKIP_REASON)
def test_generate_story_audio_integration() -> None:
    """Test generating audio for a story using the real local TTS server."""
    script = PodcastScript(
        story_id=12345,
        title="Integration Test Story",
        dialogue=[
            DialogueTurn(speaker="Host", text="This is an integration test."),
        ],
    )

    audio = generate_story_audio(script=script)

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
@pytest.mark.skipif(not _RUN_TTS_TESTS, reason=_SKIP_REASON)
def test_generate_roundup_audio_integration() -> None:
    """Test generating audio for a roundup using the real local TTS server."""
    script = RoundupScript(
        dialogue=[
            DialogueTurn(speaker="Host", text="Welcome to the weekly roundup."),
        ],
    )

    audio = generate_roundup_audio(script=script)

    assert audio.story_id is None
    assert audio.title == "Weekly Roundup"
    assert audio.filename == "roundup.wav"

    # 3. Valid WAV header check
    assert audio.audio_bytes.startswith(b"RIFF")
    assert b"WAVEfmt" in audio.audio_bytes

    # 4. Content length check
    assert len(audio.audio_bytes) > 2000
