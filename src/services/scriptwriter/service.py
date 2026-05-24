"""Service for generating podcast scripts.

These functions wrap the ScriptWriterClient to provide a clean interface
for the weekly pipeline to write podcast dialogue.
"""

from typing import Any

from src.services.scriptwriter.clients.client import get_client
from src.services.scriptwriter.models import PodcastScript, RoundupScript
from src.services.summarizer.models import ArticleSummary, CommentsSummary


def generate_story_script(
    story_id: int,
    article_summary: ArticleSummary,
    comments_summary: CommentsSummary,
    tracker: Any = None,
) -> PodcastScript:
    """Generate a conversational podcast script for a single story.

    Takes the distilled summaries of the article and its comments and
    uses the LLM to write a flowing, conversational, single-host podcast
    script segment.

    Args:
        story_id: The ID of the story.
        article_summary: The distilled points from the article.
        comments_summary: The distilled perspectives from the comments.
        tracker: Optional progress tracker dashboard.

    Returns:
        PodcastScript containing the generated dialogue turns.
    """
    client = get_client()
    return client.generate_story_script(
        story_id, article_summary, comments_summary, tracker=tracker
    )


def generate_roundup_script(
    story_scripts: list[PodcastScript], tracker: Any = None
) -> RoundupScript:
    """Generate a cohesive weekly roundup podcast script.

    Takes a list of individual story scripts and uses the LLM to write a
    flowing weekly recap that transitions smoothly between stories.

    Args:
        story_scripts: A list of individual PodcastScript domain objects.
        tracker: Optional progress tracker dashboard.

    Returns:
        RoundupScript containing the final aggregated dialogue.
    """
    client = get_client()
    return client.generate_roundup_script(story_scripts, tracker=tracker)
