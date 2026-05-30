"""Functional tests for the TTS service using real script fixtures.

These tests call the real local TTS server (Qwen3-TTS) and verify that
valid audio files are generated from the persistent script fixtures.
Requires RUN_LLM_FUNCTIONAL_TESTS=true and a running TTS server.
"""

import json
import os
from collections.abc import Generator
from pathlib import Path

import pytest

from src.services.scriptwriter.models import PodcastScript
from src.services.tts.models import AudioFile
from src.services.tts.server_manager import manage_tts_server
from src.services.tts.service import generate_story_audio

# Directory containing our persistent script fixtures
FIXTURE_DIR = (
    Path(__file__).parent.parent.parent.parent / "resources" / "script_fixtures"
)

# Toggle for running expensive/local-service functional tests
RUN_FUNCTIONAL = os.getenv("RUN_LLM_FUNCTIONAL_TESTS", "false").lower() == "true"


def get_script_fixtures() -> list[Path]:
    """Generator for loading script fixtures."""
    if not FIXTURE_DIR.exists():
        return []
    return sorted(FIXTURE_DIR.glob("*.json"))


# Directory to save generated audio for manual verification
AUDIO_RESULT_DIR = (
    Path(__file__).parent.parent.parent.parent / "tests" / "resources" / "audio_results"
)


@pytest.fixture(scope="module")
def tts_server_lifecycle() -> Generator[None, None, None]:
    """Ensure the local TTS server is running and healthy for all functional tests."""
    with manage_tts_server():
        yield


@pytest.mark.functional
@pytest.mark.skipif(not RUN_FUNCTIONAL, reason="RUN_LLM_FUNCTIONAL_TESTS not enabled")
@pytest.mark.usefixtures("tts_server_lifecycle")
@pytest.mark.parametrize("fixture_path", get_script_fixtures())
def test_tts_generation_from_fixtures(fixture_path: Path) -> None:
    """Verify that each script fixture can be converted to audio and save result."""
    # Ensure result directory exists
    AUDIO_RESULT_DIR.mkdir(parents=True, exist_ok=True)

    with fixture_path.open(encoding="utf-8") as f:
        data = json.load(f)

    script = PodcastScript(**data)

    # Act: Generate audio
    # Note: The server lifecycle is managed automatically by the module fixture
    audio = generate_story_audio(script)

    # Assert
    assert isinstance(audio, AudioFile)
    assert audio.story_id == script.story_id
    assert audio.audio_bytes is not None

    # Save the result to disk
    output_filename = fixture_path.with_suffix(".wav").name
    output_path = AUDIO_RESULT_DIR / output_filename
    output_path.write_bytes(audio.audio_bytes)

    # Basic WAV validation
    assert audio.audio_bytes.startswith(b"RIFF"), "Missing RIFF header"
    assert b"WAVEfmt" in audio.audio_bytes, "Missing WAVEfmt header"

    # Size check: A script should result in at least 50KB of audio
    assert (
        len(audio.audio_bytes) > 50000
    ), f"Audio for story {script.story_id} is suspiciously small"

    # Filename check
    assert audio.filename.endswith(".wav")
    assert str(script.story_id) in audio.filename
