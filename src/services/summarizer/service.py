"""Summarizer service — Functions for podcast-ready summarization.

Uses the local LLM (via the OpenAI-compatible endpoint) to summarize articles
and distill HN comment threads into structured, podcast-ready output.

Mock mode:
    Set MOCK_SUMMARIZER_SERVICES=true to return realistic stub data without
    making any LLM calls. Useful for local development and testing.
"""

from typing import Any

import hashlib

from src.services.summarizer.clients.client import get_client
from src.services.summarizer.models import ArticleSummary, CommentsSummary
from src.utils.cache import cache
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _get_article_summary_cache_key(text: str) -> str:
    """Generate cache key for an article summary based on text content hash."""
    text_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return f"summary:article:{text_hash}"


def _get_comments_summary_cache_key(comments_text: str) -> str:
    """Generate cache key for a comments summary based on comments text hash."""
    comments_hash = hashlib.sha256(comments_text.encode("utf-8")).hexdigest()
    return f"summary:comments:{comments_hash}"


def summarize_article(
    title: str, text: str, story_id: int | None = None, tracker: Any = None
) -> ArticleSummary:
    """Summarize an article into podcast-ready key points and narrative.

    Checks cache by article text hash first. On a miss, summarizes using
    the configured client and stores in cache.

    Args:
        title: The article title.
        text: The full article text to summarize.
        story_id: Optional HN story ID.
        tracker: Optional progress tracker dashboard.

    Returns:
        ArticleSummary with a hook, key talking points, and narrative summary.
    """
    cache_key = _get_article_summary_cache_key(text)
    cached = cache.get_json(cache_key)
    if cached:
        logger.info("Article summary cache hit for: '%s'", title)
        return ArticleSummary.model_validate(cached)

    logger.info("Invoking summarize_article service for: '%s'", title)
    client = get_client()
    result = client.summarize_article(title, text, story_id=story_id, tracker=tracker)
    cache.set_json(cache_key, result.model_dump(mode="json"))
    return result


def summarize_comments(
    story_id: int, comments_text: str, tracker: Any = None
) -> CommentsSummary:
    """Distill the most insightful comments from a HN story thread.

    Checks cache by comments text hash first. On a miss, summarizes using
    the configured client and stores in cache.

    Args:
        story_id: The HN story ID whose comments are being summarized.
        comments_text: The concatenated comment text to distill.
        tracker: Optional progress tracker dashboard.

    Returns:
        CommentsSummary with key insights, notable perspectives, and synthesis.
    """
    cache_key = _get_comments_summary_cache_key(comments_text)
    cached = cache.get_json(cache_key)
    if cached:
        logger.info("Comments summary cache hit for story %d", story_id)
        return CommentsSummary.model_validate(cached)

    logger.info("Invoking summarize_comments service for story %d", story_id)
    client = get_client()
    result = client.summarize_comments(story_id, comments_text, tracker=tracker)
    cache.set_json(cache_key, result.model_dump(mode="json"))
    return result

