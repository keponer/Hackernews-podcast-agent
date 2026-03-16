"""Summarizer tools — placeholder until clients are implemented (Commit 3).

This stub keeps the package importable while commits 2 and 3 add the
client layer. Will be replaced with the full implementation in Commit 4.
"""

from langchain_core.tools import tool

from src.tools.summarizer.models import ArticleSummary, CommentsSummary


@tool
def summarize_article(title: str, text: str) -> ArticleSummary:
    """Summarize an article's content into podcast-ready key points.

    Args:
        title: The article title.
        text: The full article text to summarize.

    Returns:
        ArticleSummary with hook, key points, and narrative summary.
    """
    raise NotImplementedError("Summarizer client not yet implemented.")


@tool
def summarize_comments(story_id: int, comments_text: str) -> CommentsSummary:
    """Distill the most insightful comments from a story's thread.

    Args:
        story_id: The HN story ID.
        comments_text: The concatenated comment text to distill.

    Returns:
        CommentsSummary with key insights, perspectives, and synthesis.
    """
    raise NotImplementedError("Summarizer client not yet implemented.")
