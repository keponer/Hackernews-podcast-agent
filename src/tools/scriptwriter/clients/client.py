"""Client interface for the Script Writer tool."""

from abc import ABC, abstractmethod
from typing import Any

from src.tools.scriptwriter.models import PodcastScript, RoundupScript


class ScriptWriterClient(ABC):
    """Interface for LLM-powered script writing operations."""

    @abstractmethod
    def generate_story_script(
        self,
        story_id: int,
        article_summary: dict[str, Any],
        comments_summary: dict[str, Any],
    ) -> PodcastScript:
        """Generate a single-story podcast script.

        Args:
            story_id: The HN story ID.
            article_summary: Dict representation of the ArticleSummary.
            comments_summary: Dict representation of the CommentsSummary.

        Returns:
            PodcastScript containing conversational dialogue.
        """
        ...

    @abstractmethod
    def generate_roundup_script(
        self, story_scripts: list[PodcastScript]
    ) -> RoundupScript:
        """Generate a summarized weekly roundup script.

        Args:
            story_scripts: The list of completed single-story PodcastScripts.

        Returns:
            RoundupScript containing the aggregated, fast-paced recap.
        """
        ...
