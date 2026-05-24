"""Client interface for the Script Writer tool."""

from abc import ABC, abstractmethod
from typing import Any

from src.services.scriptwriter.models import PodcastScript, RoundupScript
from src.services.summarizer.models import ArticleSummary, CommentsSummary


class ScriptWriterClient(ABC):
    """Interface for LLM-powered script writing operations."""

    @abstractmethod
    def generate_story_script(
        self,
        story_id: int,
        article_summary: ArticleSummary,
        comments_summary: CommentsSummary,
        tracker: Any = None,
    ) -> PodcastScript:
        """Generate a single-story podcast script.

        Args:
            story_id: The HN story ID.
            article_summary: The ArticleSummary object.
            comments_summary: The CommentsSummary object.
            tracker: Optional progress tracker dashboard.

        Returns:
            PodcastScript containing conversational dialogue.
        """
        ...

    @abstractmethod
    def generate_roundup_script(
        self, story_scripts: list[PodcastScript], tracker: Any = None
    ) -> RoundupScript:
        """Generate a summarized weekly roundup script.

        Args:
            story_scripts: The list of completed single-story PodcastScripts.
            tracker: Optional progress tracker dashboard.

        Returns:
            RoundupScript containing the aggregated, fast-paced recap.
        """
        ...


def get_client() -> ScriptWriterClient:
    """Factory function to get the appropriate client based on the environment.

    Returns a mock client when MOCK_SCRIPTWRITER_TOOLS=true, otherwise the
    real LLM-powered client.
    """
    from src.config.scriptwriter_settings import scriptwriter_settings

    if scriptwriter_settings.MOCK_SCRIPTWRITER_SERVICES:
        from src.services.scriptwriter.clients.mock_client import ScriptWriterMockClient

        return ScriptWriterMockClient()

    from src.services.scriptwriter.clients.real_client import ScriptWriterRealClient

    return ScriptWriterRealClient()
