import os

import pytest

from src.config.scriptwriter_settings import scriptwriter_settings
from src.config.summarizer_settings import summarizer_settings
from src.pipeline.orchestrator import run_weekly_pipeline

RUN_FUNCTIONAL = os.getenv("RUN_LLM_FUNCTIONAL_TESTS", "false").lower() == "true"


@pytest.fixture
def fast_generation_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Patch settings heavily to constrain generation length so tests run faster."""
    # Reduce Summarizer Settings
    monkeypatch.setattr(summarizer_settings, "SUMMARY_ARTICLE_MIN_WORDS", 50)
    monkeypatch.setattr(summarizer_settings, "SUMMARY_ARTICLE_MAX_WORDS", 100)
    monkeypatch.setattr(summarizer_settings, "SUMMARY_ARTICLE_MIN_KEY_POINTS", 1)
    monkeypatch.setattr(summarizer_settings, "SUMMARY_ARTICLE_MAX_KEY_POINTS", 2)

    monkeypatch.setattr(summarizer_settings, "SUMMARY_COMMENTS_MIN_WORDS", 30)
    monkeypatch.setattr(summarizer_settings, "SUMMARY_COMMENTS_MAX_WORDS", 50)
    monkeypatch.setattr(summarizer_settings, "SUMMARY_COMMENTS_MIN_INSIGHTS", 1)
    monkeypatch.setattr(summarizer_settings, "SUMMARY_COMMENTS_MAX_INSIGHTS", 2)
    monkeypatch.setattr(summarizer_settings, "SUMMARY_COMMENTS_MIN_PERSPECTIVES", 1)
    monkeypatch.setattr(summarizer_settings, "SUMMARY_COMMENTS_MAX_PERSPECTIVES", 2)

    # Reduce Scriptwriter Settings
    monkeypatch.setattr(scriptwriter_settings, "STORY_SCRIPT_MIN_TURNS", 2)
    monkeypatch.setattr(scriptwriter_settings, "STORY_SCRIPT_MAX_TURNS", 4)
    monkeypatch.setattr(scriptwriter_settings, "STORY_SCRIPT_MIN_WORDS", 50)
    monkeypatch.setattr(scriptwriter_settings, "STORY_SCRIPT_MAX_WORDS", 100)

    monkeypatch.setattr(scriptwriter_settings, "ROUNDUP_SCRIPT_MIN_TURNS", 2)
    monkeypatch.setattr(scriptwriter_settings, "ROUNDUP_SCRIPT_MAX_TURNS", 4)
    monkeypatch.setattr(scriptwriter_settings, "ROUNDUP_SCRIPT_MIN_WORDS", 100)
    monkeypatch.setattr(scriptwriter_settings, "ROUNDUP_SCRIPT_MAX_WORDS", 200)


@pytest.mark.e2e
@pytest.mark.slow
@pytest.mark.skipif(not RUN_FUNCTIONAL, reason="RUN_LLM_FUNCTIONAL_TESTS not enabled")
@pytest.mark.usefixtures("fast_generation_settings")
@pytest.mark.asyncio
async def test_orchestrator_e2e_2_stories() -> None:
    """Run the pipeline end-to-end for 2 stories using real dependencies.

    This ensures that Phase 1 (content collection), Phase 2 (LLM content processing),
    and Phase 3 (TTS audio generation) all connect together correctly.
    """
    # Act
    audio_files = await run_weekly_pipeline(story_count=2)

    # Assert
    # We expect 2 story audio files + 1 weekly roundup = 3 files total.
    assert len(audio_files) == 3, f"Expected 3 audio files, got {len(audio_files)}"

    # Validate that the actual files contain some bytes
    for audio_file in audio_files:
        assert len(audio_file.audio_bytes) > 0, "Audio file has no bytes"
        assert audio_file.filename.endswith(".wav"), "Audio file must be .wav"
