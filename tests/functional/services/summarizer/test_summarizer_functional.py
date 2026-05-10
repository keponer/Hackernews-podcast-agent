"""Functional tests for the Summarizer service using real HN data fixtures.

These tests load previously saved HN stories (articles + comments) and feed them
into the real Summarizer service. Requires a running local LLM server.
"""

import os
import re
from pathlib import Path

import pytest

from src.services.summarizer.models import ArticleSummary, CommentsSummary
from src.services.summarizer.service import summarize_article, summarize_comments

# Flag to enable functional tests (requires local LLM running)
RUN_LLM_FUNCTIONAL_TESTS = (
    os.getenv("RUN_LLM_FUNCTIONAL_TESTS", "false").lower() == "true"
)
SKIP_REASON = (
    "Functional tests require RUN_LLM_FUNCTIONAL_TESTS=true and a running local LLM."
)

FIXTURE_DIR = (
    Path(__file__).parent.parent.parent.parent / "resources" / "hn_fixtures"
).resolve()


def get_fixtures() -> list[str]:
    """Load fixture filenames from the resources directory."""
    if not FIXTURE_DIR.exists():
        return []

    return sorted([f.name for f in FIXTURE_DIR.iterdir() if f.suffix == ".md"])


@pytest.mark.functional
@pytest.mark.skipif(not RUN_LLM_FUNCTIONAL_TESTS, reason=SKIP_REASON)
@pytest.mark.parametrize("fixture_file", get_fixtures())
def test_summarize_hn_fixtures(fixture_file: str) -> None:
    """Test that the summarizer correctly processes real HN data fixtures."""
    filepath = FIXTURE_DIR / fixture_file
    with filepath.open(encoding="utf-8") as f:
        content = f.read()

    # Simple parsing of the custom MD format
    # Frontmatter
    fm_match = re.search(r"^---\n(.*?)\n---\n", content, re.DOTALL)
    if not fm_match:
        pytest.fail(f"Could not find frontmatter in {fixture_file}")

    fm_text = fm_match.group(1)
    fm_data = {}
    for line in fm_text.split("\n"):
        if ":" in line:
            k, v = line.split(":", 1)
            fm_data[k.strip()] = v.strip()

    # Article Content
    article_match = re.search(
        r"# Article Content\n\n(.*?)\n\n# Comments", content, re.DOTALL
    )
    article_text = article_match.group(1).strip() if article_match else ""

    # Comments
    comments_match = re.search(r"# Comments\n\n(.*)$", content, re.DOTALL)
    comments_text = comments_match.group(1).strip() if comments_match else ""

    # 1. Test Article Summarization
    if article_text and article_text != "No article content available.":
        print(f"\n--- Testing Article Summarization for {fixture_file} ---")
        article_result = summarize_article(
            title=fm_data.get("title", "Unknown"), text=article_text
        )
        assert isinstance(article_result, ArticleSummary)
        assert len(article_result.hook) > 0
        assert len(article_result.key_points) >= 1
        assert len(article_result.summary) > 0

    # 2. Test Comments Summarization
    if comments_text and comments_text != "No comments available.":
        print(f"\n--- Testing Comments Summarization for {fixture_file} ---")
        story_id = int(fm_data.get("id", 0))
        comments_result = summarize_comments(
            story_id=story_id, comments_text=comments_text
        )
        assert isinstance(comments_result, CommentsSummary)
        assert comments_result.story_id == story_id
        assert len(comments_result.key_insights) >= 1
        assert len(comments_result.summary) > 0
