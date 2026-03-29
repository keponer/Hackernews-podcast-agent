"""End-to-End test for the pipeline orchestrator."""

import pytest

from src.pipeline.orchestrator import run_weekly_pipeline


@pytest.mark.e2e
@pytest.mark.slow
def test_orchestrator_e2e_2_stories() -> None:
    """Run the pipeline end-to-end for 2 stories using real dependencies.

    This ensures that Phase 1 (content collection), Phase 2 (LLM content processing),
    and Phase 3 (TTS audio generation) all connect together correctly.
    """
    # Act
    audio_files = run_weekly_pipeline(story_count=2)

    # Assert
    # We expect 2 story audio files + 1 weekly roundup = 3 files total.
    assert len(audio_files) == 3, f"Expected 3 audio files, got {len(audio_files)}"

    # Validate that the actual files contain some bytes
    for audio_file in audio_files:
        assert len(audio_file.audio_bytes) > 0, "Audio file has no bytes"
        assert audio_file.filename.endswith(".wav"), "Audio file must be .wav"
