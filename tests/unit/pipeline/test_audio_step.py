"""Unit tests for the audio generation step of the pipeline."""

from typing import Any
from unittest.mock import Mock

import pytest

from src.pipeline.audio_step import generate_audio
from src.pipeline.models import GeneratedScripts
from src.services.scriptwriter.models import DialogueTurn, PodcastScript, RoundupScript
from src.services.tts.models import AudioFile


@pytest.fixture(autouse=True)
def mock_manage_tts_server(mocker: Mock) -> Any:
    """Mock the manage_tts_server context manager to prevent spawning.

    This prevents spawning processes or making HTTP calls during unit tests.
    """
    return mocker.patch("src.pipeline.audio_step.manage_tts_server")


def test_generate_audio_success(mocker: Mock) -> None:
    # Setup test data
    roundup = RoundupScript(dialogue=[DialogueTurn(speaker="Host", text="Roundup")])
    script1 = PodcastScript(
        story_id=1, title="Story 1", dialogue=[DialogueTurn(speaker="Host", text="Hi")]
    )

    scripts = GeneratedScripts(story_scripts=[script1], roundup_script=roundup)

    mock_roundup_audio = AudioFile(
        title="Roundup", audio_bytes=b"audio", filename="roundup.wav"
    )
    mock_story_audio = AudioFile(
        story_id=1, title="Story 1", audio_bytes=b"audio", filename="story-1.wav"
    )

    # Mocks
    mocker.patch("src.pipeline.audio_step.generate_roundup_audio").return_value = (
        mock_roundup_audio
    )
    mocker.patch("src.pipeline.audio_step.generate_story_audio").return_value = (
        mock_story_audio
    )

    # Execution
    result = generate_audio(scripts)

    # Verification
    assert len(result) == 2
    assert result[0] == mock_roundup_audio
    assert result[1] == mock_story_audio


def test_generate_audio_partial_failure(mocker: Mock) -> None:
    # Setup test data
    roundup = RoundupScript(dialogue=[DialogueTurn(speaker="Host", text="Roundup")])
    script1 = PodcastScript(
        story_id=1, title="Story 1", dialogue=[DialogueTurn(speaker="Host", text="Hi")]
    )
    script2 = PodcastScript(
        story_id=2, title="Story 2", dialogue=[DialogueTurn(speaker="Host", text="Hi")]
    )

    scripts = GeneratedScripts(story_scripts=[script1, script2], roundup_script=roundup)

    mock_roundup_audio = AudioFile(
        title="Roundup", audio_bytes=b"x", filename="roundup.wav"
    )
    mock_story_audio = AudioFile(
        story_id=2, title="Story 2", audio_bytes=b"y", filename="story-2.wav"
    )

    # Mocks
    mocker.patch("src.pipeline.audio_step.generate_roundup_audio").return_value = (
        mock_roundup_audio
    )

    # Fail the first story audio, but succeed on the second.
    mocker.patch("src.pipeline.audio_step.generate_story_audio").side_effect = [
        Exception("TTS Crash"),
        mock_story_audio,
    ]

    # Execution
    result = generate_audio(scripts)

    # Verification
    assert len(result) == 2
    assert result[0] == mock_roundup_audio
    assert result[1] == mock_story_audio


def test_generate_audio_empty_stories(mocker: Mock) -> None:
    roundup = RoundupScript(dialogue=[DialogueTurn(speaker="Host", text="Roundup")])
    scripts = GeneratedScripts(story_scripts=[], roundup_script=roundup)

    mock_roundup_audio = AudioFile(
        title="Roundup", audio_bytes=b"x", filename="roundup.wav"
    )

    mocker.patch("src.pipeline.audio_step.generate_roundup_audio").return_value = (
        mock_roundup_audio
    )

    result = generate_audio(scripts)

    assert len(result) == 1
    assert result[0] == mock_roundup_audio
