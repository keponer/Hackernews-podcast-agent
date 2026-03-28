"""Integration test for the pipeline orchestrator."""

import pytest

from src.pipeline.orchestrator import run_weekly_pipeline


def test_run_weekly_pipeline_integration_mocked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify that the full pipeline executes cleanly when all tools are mocked."""
    monkeypatch.setenv("MOCK_HACKERNEWS_TOOLS", "true")
    monkeypatch.setenv("MOCK_SCRAPER_TOOLS", "true")
    monkeypatch.setenv("MOCK_SUMMARIZER_TOOLS", "true")
    monkeypatch.setenv("MOCK_SCRIPTWRITER_TOOLS", "true")
    monkeypatch.setenv("MOCK_TTS_TOOLS", "true")

    # The pipeline should run end-to-end without raising exceptions.
    # We test with a single story to ensure it flows through all 3 phases.
    run_weekly_pipeline(story_count=1)
