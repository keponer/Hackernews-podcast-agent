"""Integration test for the pipeline orchestrator."""

import pytest

from src.pipeline.orchestrator import run_weekly_pipeline


@pytest.mark.asyncio
async def test_run_weekly_pipeline_integration_mocked(
    monkeypatch: pytest.MonkeyPatch, tmp_path: pytest.TempPathFactory
) -> None:
    """Verify that the full pipeline executes cleanly when all tools are mocked."""
    # Patch the global settings instances directly to ensure mocks are used
    from src.config.audio_converter_settings import audio_converter_settings
    from src.config.scriptwriter_settings import scriptwriter_settings
    from src.config.settings import settings
    from src.config.summarizer_settings import summarizer_settings
    from src.config.tts_settings import tts_settings

    monkeypatch.setattr(settings, "MOCK_HACKERNEWS_SERVICES", True)
    monkeypatch.setattr(settings, "MOCK_SCRAPER_SERVICES", True)
    monkeypatch.setattr(summarizer_settings, "MOCK_SUMMARIZER_SERVICES", True)
    monkeypatch.setattr(scriptwriter_settings, "MOCK_SCRIPTWRITER_SERVICES", True)
    monkeypatch.setattr(tts_settings, "MOCK_TTS_SERVICES", True)
    monkeypatch.setattr(audio_converter_settings, "MOCK_AUDIO_CONVERTER_SERVICES", True)

    # Prevent saving mock audio to the real output folder
    monkeypatch.setattr(settings, "OUTPUT_DIR", str(tmp_path))

    # The pipeline should run end-to-end without raising exceptions.
    # We test with a single story to ensure it flows through all 4 phases.
    await run_weekly_pipeline(story_count=1)
