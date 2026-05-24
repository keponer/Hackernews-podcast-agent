"""Client interface for the Summarizer tool."""

from abc import ABC, abstractmethod
from typing import Any

from src.services.summarizer.models import ArticleSummary, CommentsSummary


class SummarizerClient(ABC):
    """Interface for LLM-powered summarization operations."""

    @abstractmethod
    def summarize_article(
        self, title: str, text: str, story_id: int | None = None, tracker: Any = None
    ) -> ArticleSummary:
        """Summarize an article into podcast-ready key points.

        Args:
            title: The article title.
            text: The full article text.
            story_id: Optional HN story ID.
            tracker: Optional progress tracker dashboard.

        Returns:
            ArticleSummary with hook, key points, and narrative summary.
        """
        ...

    @abstractmethod
    def summarize_comments(
        self, story_id: int, comments_text: str, tracker: Any = None
    ) -> CommentsSummary:
        """Distill the most insightful comments from a story's thread.

        Args:
            story_id: The HN story ID.
            comments_text: The concatenated comment text to distill.
            tracker: Optional progress tracker dashboard.

        Returns:
            CommentsSummary with insights, perspectives, and synthesis.
        """
        ...


def get_client() -> SummarizerClient:
    """Factory function to get the appropriate client based on the environment.

    Returns a mock client when MOCK_SUMMARIZER_SERVICES=true, otherwise the
    real LLM-powered client.
    """
    from src.config.summarizer_settings import summarizer_settings

    if summarizer_settings.MOCK_SUMMARIZER_SERVICES:
        from src.services.summarizer.clients.mock_client import SummarizerMockClient

        return SummarizerMockClient()

    from src.services.summarizer.clients.real_client import SummarizerRealClient

    return SummarizerRealClient()
