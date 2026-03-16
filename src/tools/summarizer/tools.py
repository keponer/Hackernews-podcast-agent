"""Summarizer tools — LangGraph-compatible tools for podcast-ready summarization.

Uses the local LLM (via the OpenAI-compatible endpoint) to summarize articles
and distill HN comment threads into structured, podcast-ready output.

Mock mode:
    Set MOCK_SUMMARIZER_TOOLS=true to return realistic stub data without
    making any LLM calls. Useful for local development and testing.
"""

from langchain_core.tools import tool

from src.tools.summarizer.clients.client import get_client
from src.tools.summarizer.models import ArticleSummary, CommentsSummary
from src.utils.logger import get_logger

logger = get_logger(__name__)


@tool
def summarize_article(title: str, text: str) -> ArticleSummary:
    """Summarize an article into podcast-ready key points and narrative.

    Returns mock data when MOCK_SUMMARIZER_TOOLS=true, otherwise calls the
    local LLM server via the OpenAI-compatible endpoint.

    Args:
        title: The article title.
        text: The full article text to summarize.

    Returns:
        ArticleSummary with a hook, key talking points, and narrative summary.
    """
    logger.info("Invoking summarize_article tool for: '%s'", title)
    client = get_client()
    return client.summarize_article(title, text)


@tool
def summarize_comments(story_id: int, comments_text: str) -> CommentsSummary:
    """Distill the most insightful comments from a HN story thread.

    Returns mock data when MOCK_SUMMARIZER_TOOLS=true, otherwise calls the
    local LLM server via the OpenAI-compatible endpoint.

    Args:
        story_id: The HN story ID whose comments are being summarized.
        comments_text: The concatenated comment text to distill.

    Returns:
        CommentsSummary with key insights, notable perspectives, and synthesis.
    """
    logger.info("Invoking summarize_comments tool for story %d", story_id)
    client = get_client()
    return client.summarize_comments(story_id, comments_text)
