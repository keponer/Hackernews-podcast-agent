"""Unit tests for the TTS models."""

import pytest

from src.services.tts.models import AudioFile


def test_audio_file_creation_story_episode() -> None:
    """Test valid AudioFile instantiation for a per-story episode."""
    audio = AudioFile(
        story_id=42,
        title="Some HN Story",
        audio_bytes=b"RIFF...WAV",
        filename="001-some-hn-story.wav",
    )

    assert audio.story_id == 42
    assert audio.title == "Some HN Story"
    assert audio.audio_bytes == b"RIFF...WAV"
    assert audio.filename == "001-some-hn-story.wav"


def test_audio_file_creation_roundup_episode() -> None:
    """Test valid AudioFile instantiation for the weekly roundup (story_id is None)."""
    audio = AudioFile(
        story_id=None,
        title="Weekly Roundup",
        audio_bytes=b"\x00\x01\x02",
        filename="roundup.wav",
    )

    assert audio.story_id is None
    assert audio.title == "Weekly Roundup"


def test_audio_file_story_id_defaults_to_none() -> None:
    """Test that story_id is optional and defaults to None."""
    audio = AudioFile(
        title="Roundup",
        audio_bytes=b"data",
        filename="roundup.wav",
    )

    assert audio.story_id is None


def test_audio_file_missing_required_fields() -> None:
    """Test AudioFile validation rejects objects missing required fields."""
    # Missing title
    with pytest.raises(ValueError):
        AudioFile.model_validate(
            {"story_id": 1, "audio_bytes": b"data", "filename": "f.wav"}
        )

    # Missing audio_bytes
    with pytest.raises(ValueError):
        AudioFile.model_validate({"story_id": 1, "title": "T", "filename": "f.wav"})

    # Missing filename
    with pytest.raises(ValueError):
        AudioFile.model_validate({"story_id": 1, "title": "T", "audio_bytes": b"data"})
