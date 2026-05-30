"""Functional tests for the Scriptwriter service using real summary fixtures.

These tests load previously generated summaries (article + comments) and feed them
into the real Scriptwriter service. Requires a running local LLM server.
"""

import os
from pathlib import Path

import pytest

from src.services.scriptwriter.models import PodcastScript
from src.services.scriptwriter.service import generate_story_script
from src.services.summarizer.models import ArticleSummary, CommentsSummary

# Flag to enable functional tests (requires local LLM running)
RUN_LLM_FUNCTIONAL_TESTS = (
    os.getenv("RUN_LLM_FUNCTIONAL_TESTS", "false").lower() == "true"
)
SKIP_REASON = (
    "Functional tests require RUN_LLM_FUNCTIONAL_TESTS=true and a running local LLM."
)

SUMMARY_FIXTURE_DIR = (
    Path(__file__).parent.parent.parent.parent / "resources" / "summary_fixtures"
).resolve()


def get_fixtures() -> list[str]:
    """Load summary fixture filenames from the resources directory."""
    if not SUMMARY_FIXTURE_DIR.exists():
        return []

    return sorted(
        [f.name for f in SUMMARY_FIXTURE_DIR.iterdir() if f.suffix == ".json"]
    )


@pytest.mark.functional
@pytest.mark.skipif(not RUN_LLM_FUNCTIONAL_TESTS, reason=SKIP_REASON)
@pytest.mark.parametrize("fixture_file", get_fixtures())
def test_generate_story_script_functional(fixture_file: str) -> None:
    """Test that the scriptwriter correctly processes real summary fixtures."""
    import json

    filepath = SUMMARY_FIXTURE_DIR / fixture_file
    with filepath.open(encoding="utf-8") as f:
        data = json.load(f)

    story_id = data["story_id"]
    article_data = data.get("article_summary")
    comments_data = data.get("comments_summary")

    if not article_data or not comments_data:
        pytest.skip(f"Incomplete summary data in {fixture_file}")

    # Parse into Pydantic models
    article_summary = ArticleSummary(**article_data)
    comments_summary = CommentsSummary(**comments_data)

    print(f"\n--- Testing Scriptwriter for {fixture_file} ---")
    result = generate_story_script(
        story_id=story_id,
        article_summary=article_summary,
        comments_summary=comments_summary,
    )

    # Basic validations
    assert isinstance(result, PodcastScript)
    assert result.story_id == story_id
    assert len(result.dialogue) >= 3  # Should have at least a few turns
    assert any("Speaker 1" in turn.speaker for turn in result.dialogue)

    # Check that text is non-empty
    for turn in result.dialogue:
        assert len(turn.text) > 0
