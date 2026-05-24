"""Mock implementation of ScriptWriterClient for testing.

Returns deterministic, realistic stub data without hitting any external API
or local LLM server. Used when MOCK_SCRIPTWRITER_SERVICES=true.
"""

from typing import Any

from src.services.scriptwriter.clients.client import ScriptWriterClient
from src.services.scriptwriter.models import DialogueTurn, PodcastScript, RoundupScript
from src.services.summarizer.models import ArticleSummary, CommentsSummary
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ScriptWriterMockClient(ScriptWriterClient):
    """Implementation that returns realistic stub data for testing."""

    def generate_story_script(
        self,
        story_id: int,
        article_summary: ArticleSummary,
        comments_summary: CommentsSummary,
        tracker: Any = None,
    ) -> PodcastScript:
        """Return a mock podcast script."""
        _ = comments_summary
        _ = tracker
        logger.info("MOCK: Generating podcast script for story %d", story_id)

        title = (
            article_summary.title if article_summary.title else f"Mock Story {story_id}"
        )

        turn1 = DialogueTurn(
            speaker="Host", text=f"Welcome back. Let's dive into {title}."
        )
        turn2 = DialogueTurn(speaker="Host", text="This is a fascinating discussion.")

        return PodcastScript(
            story_id=story_id,
            title=title,
            dialogue=[turn1, turn2],
        )

    def generate_roundup_script(
        self, story_scripts: list[PodcastScript], tracker: Any = None  # noqa: ARG002
    ) -> RoundupScript:
        """Return a mock weekly roundup script."""
        logger.info("MOCK: Generating weekly roundup script")

        turn1 = DialogueTurn(speaker="Host", text="Welcome to the weekly roundup.")
        turn2 = DialogueTurn(
            speaker="Host", text=f"We have {len(story_scripts)} stories."
        )

        return RoundupScript(
            dialogue=[turn1, turn2],
        )
