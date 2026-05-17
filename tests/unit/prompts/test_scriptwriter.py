"""Unit tests for the scriptwriter prompt builders."""

from src.config.scriptwriter_settings import ScriptWriterSettings
from src.prompts.scriptwriter import get_roundup_script_prompt, get_story_script_prompt
from src.services.scriptwriter.models import DialogueTurn, PodcastScript
from src.services.summarizer.models import ArticleSummary, CommentsSummary


def test_get_story_script_prompt() -> None:
    """Test the single-story script prompt contains constraints and input data."""
    settings = ScriptWriterSettings(
        STORY_SCRIPT_MIN_TURNS=5,
        STORY_SCRIPT_MAX_TURNS=15,
        STORY_SCRIPT_MIN_WORDS=400,
        STORY_SCRIPT_MAX_WORDS=800,
    )

    article_summary = ArticleSummary(
        title="Test Story", hook="This is a hook.", key_points=[], summary="A summary."
    )
    comments_summary = CommentsSummary(
        story_id=1,
        total_comments_analyzed=10,
        key_insights=["Insight 1"],
        notable_perspectives=[],
        summary="C summary.",
    )

    prompt = get_story_script_prompt(settings, article_summary, comments_summary)

    # Check that settings constraints are in the prompt
    assert "Between 5 and 15 turns total" in prompt
    assert "roughly 400 to 800 words" in prompt

    # Check that input data is in the prompt
    assert "Test Story" in prompt
    assert "This is a hook." in prompt
    assert "Insight 1" in prompt


def test_get_roundup_script_prompt() -> None:
    """Test the roundup script prompt contains settings constraints and input data."""
    settings = ScriptWriterSettings(
        ROUNDUP_SCRIPT_MIN_TURNS=10,
        ROUNDUP_SCRIPT_MAX_TURNS=25,
        ROUNDUP_SCRIPT_MIN_WORDS=1000,
        ROUNDUP_SCRIPT_MAX_WORDS=2000,
        ROUNDUP_SCRIPT_OPENER_WORDS=200,
        ROUNDUP_SCRIPT_STORY_PREVIEW_MIN_WORDS=280,
        ROUNDUP_SCRIPT_STORY_PREVIEW_MAX_WORDS=320,
        ROUNDUP_SCRIPT_FINAL_HOOK_WORDS=100,
    )

    story_scripts = [
        PodcastScript(
            story_id=1,
            title="Story A",
            dialogue=[DialogueTurn(speaker="Host", text="Hello A.")],
        ),
        PodcastScript(
            story_id=2,
            title="Story B",
            dialogue=[DialogueTurn(speaker="Host", text="Hello B.")],
        ),
    ]

    prompt = get_roundup_script_prompt(settings, story_scripts)

    # Check that settings constraints are in the prompt
    assert "Exactly 10 to 25 total dialogue turns in the JSON array" in prompt
    assert "Strictly between 1000 and 2000 words" in prompt

    # Check that input data is in the prompt
    assert "Story A" in prompt
    assert "Story B" in prompt
