"""Mock implementation of the SummarizerClient for testing."""

from typing import Any

from src.services.summarizer.clients.client import SummarizerClient
from src.services.summarizer.models import ArticleSummary, CommentsSummary
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SummarizerMockClient(SummarizerClient):
    """Returns realistic stub summaries without calling any LLM.

    Use this client in tests or local development by setting
    MOCK_SUMMARIZER_SERVICES=true.
    """

    def summarize_article(
        self,
        title: str,
        text: str,  # noqa: ARG002
        story_id: int | None = None,  # noqa: ARG002
        tracker: Any = None,  # noqa: ARG002
    ) -> ArticleSummary:
        logger.info("MockClient: returning mock article summary for '%s'", title)
        return ArticleSummary(
            title=title,
            hook=(
                "This story explores a fascinating development in the tech world "
                "that has the community talking."
            ),
            key_points=[
                "The article introduces a novel approach to a common problem.",
                "Early adopters report significant performance improvements.",
                "The project is open source and gaining traction on GitHub.",
            ],
            summary=(
                "This is a mock summary generated for testing purposes. "
                "It stands in for a real LLM-powered article summary and contains "
                "enough text to simulate the output a podcast host would receive. "
                "The actual implementation will call the local LLM via the "
                "OpenAI-compatible endpoint and return a structured, podcast-ready "
                "narrative based on the article content."
            ),
        )

    def summarize_comments(
        self,
        story_id: int,
        comments_text: str,  # noqa: ARG002
        tracker: Any = None,  # noqa: ARG002
    ) -> CommentsSummary:
        logger.info(
            "MockClient: returning mock comments summary for story %d", story_id
        )
        return CommentsSummary(
            story_id=story_id,
            total_comments_analyzed=42,
            key_insights=[
                "Community members highlight the scalability implications.",
                "Several engineers share real-world experience with similar systems.",
                "The consensus is cautiously optimistic, with some edge case concerns.",
            ],
            notable_perspectives=[
                "One commenter argues this solves the wrong problem entirely.",
                "An experienced practitioner notes this echoes a pattern from the 90s.",
            ],
            summary=(
                "This is a mock comments summary generated for testing purposes. "
                "It simulates the distilled community reaction a podcast host would "
                "receive. The actual implementation will process the HN comment thread "
                "and surface the most informative insights and contrarian viewpoints."
            ),
        )
