"""LangGraph tools for generating podcast scripts.

These tools wrap the ScriptWriterClient to provide a clean interface
for the workflow agents to call via LangChain.
"""

from langchain_core.tools import tool

from src.tools.scriptwriter.clients.client import get_client
from src.tools.scriptwriter.models import PodcastScript, RoundupScript
from src.tools.summarizer.models import ArticleSummary, CommentsSummary


@tool("generate_story_script")
def generate_story_script(
    story_id: int, article_summary: ArticleSummary, comments_summary: CommentsSummary
) -> PodcastScript:
    """Generate a conversational podcast script for a single story.

    Takes the distilled summaries of the article and its comments and
    uses the LLM to write a flowing, conversational, single-host podcast
    script segment.

    Args:
        story_id: The ID of the story.
        article_summary: The distilled points from the article.
        comments_summary: The distilled perspectives from the comments.

    Returns:
        PodcastScript containing the generated dialogue turns.
    """
    client = get_client()
    return client.generate_story_script(story_id, article_summary, comments_summary)


@tool("generate_roundup_script")
def generate_roundup_script(story_scripts: list[PodcastScript]) -> RoundupScript:
    """Generate a cohesive weekly roundup podcast script.

    Takes a list of individual story scripts and uses the LLM to write a
    flowing weekly recap that transitions smoothly between stories.

    Args:
        story_scripts: A list of individual PodcastScript domain objects.

    Returns:
        RoundupScript containing the final aggregated dialogue.
    """
    client = get_client()
    return client.generate_roundup_script(story_scripts)
