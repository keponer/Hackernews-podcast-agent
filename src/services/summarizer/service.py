"""Summarizer service — Functions for podcast-ready summarization.

Uses the local LLM (via the OpenAI-compatible endpoint) to summarize articles
and distill HN comment threads into structured, podcast-ready output.

Mock mode:
    Set MOCK_SUMMARIZER_SERVICES=true to return realistic stub data without
    making any LLM calls. Useful for local development and testing.
"""

from typing import Any

from src.services.summarizer.clients.client import get_client
from src.services.summarizer.models import ArticleSummary, CommentsSummary
from src.utils.logger import get_logger

logger = get_logger(__name__)


def summarize_article(
    title: str, text: str, story_id: int | None = None, tracker: Any = None
) -> ArticleSummary:
    """Summarize an article into podcast-ready key points and narrative.

    Returns mock data when MOCK_SUMMARIZER_SERVICES=true, otherwise calls the
    local LLM server via the OpenAI-compatible endpoint.

    Args:
        title: The article title.
        text: The full article text to summarize.
        story_id: Optional HN story ID.
        tracker: Optional progress tracker dashboard.

    Returns:
        ArticleSummary with a hook, key talking points, and narrative summary.
    """
    logger.info("Invoking summarize_article service for: '%s'", title)
    client = get_client()
    return client.summarize_article(title, text, story_id=story_id, tracker=tracker)


def summarize_comments(
    story_id: int, comments_text: str, tracker: Any = None
) -> CommentsSummary:
    """Distill the most insightful comments from a HN story thread.

    Returns mock data when MOCK_SUMMARIZER_SERVICES=true, otherwise calls the
    local LLM server via the OpenAI-compatible endpoint.

    Args:
        story_id: The HN story ID whose comments are being summarized.
        comments_text: The concatenated comment text to distill.
        tracker: Optional progress tracker dashboard.

    Returns:
        CommentsSummary with key insights, notable perspectives, and synthesis.
    """
    logger.info("Invoking summarize_comments service for story %d", story_id)
    client = get_client()
    return client.summarize_comments(story_id, comments_text, tracker=tracker)
