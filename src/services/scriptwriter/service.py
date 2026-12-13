"""Service for generating podcast scripts.

These functions wrap the ScriptWriterClient to provide a clean interface
for the weekly pipeline to write podcast dialogue.
"""

import hashlib
import json
from typing import Any

from src.services.scriptwriter.clients.client import get_client
from src.services.scriptwriter.models import PodcastScript, RoundupScript
from src.services.summarizer.models import ArticleSummary, CommentsSummary
from src.utils.cache import cache
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _get_story_script_cache_key(
    article_summary: ArticleSummary, comments_summary: CommentsSummary
) -> str:
    """Generate cache key for a story script based on input summary hashes."""
    input_data = article_summary.model_dump_json() + comments_summary.model_dump_json()
    input_hash = hashlib.sha256(input_data.encode("utf-8")).hexdigest()
    return f"script:story:{input_hash}"


def _get_roundup_script_cache_key(story_scripts: list[PodcastScript]) -> str:
    """Generate cache key for a roundup script based on story scripts hashes."""
    scripts_json = json.dumps([s.model_dump(mode="json") for s in story_scripts])
    input_hash = hashlib.sha256(scripts_json.encode("utf-8")).hexdigest()
    return f"script:roundup:{input_hash}"


def generate_story_script(
    story_id: int,
    article_summary: ArticleSummary,
    comments_summary: CommentsSummary,
    tracker: Any = None,
) -> PodcastScript:
    """Generate a conversational podcast script for a single story.

    Checks cache by article + comments summaries hash first. On a miss,
    generates using the configured client and stores in cache.

    Args:
        story_id: The ID of the story.
        article_summary: The distilled points from the article.
        comments_summary: The distilled perspectives from the comments.
        tracker: Optional progress tracker dashboard.

    Returns:
        PodcastScript containing the generated dialogue turns.
    """
    cache_key = _get_story_script_cache_key(article_summary, comments_summary)
    cached = cache.get_json(cache_key)
    if cached:
        logger.info("Podcast script cache hit for story %d", story_id)
        return PodcastScript.model_validate(cached)

    logger.info("Generating podcast script for story %d", story_id)
    client = get_client()
    result = client.generate_story_script(
        story_id, article_summary, comments_summary, tracker=tracker
    )
    cache.set_json(cache_key, result.model_dump(mode="json"))
    return result


def generate_roundup_script(
    story_scripts: list[PodcastScript], tracker: Any = None
) -> RoundupScript:
    """Generate a cohesive weekly roundup podcast script.

    Checks cache by the hash of story scripts first. On a miss,
    generates using the configured client and stores in cache.

    Args:
        story_scripts: A list of individual PodcastScript domain objects.
        tracker: Optional progress tracker dashboard.

    Returns:
        RoundupScript containing the final aggregated dialogue.
    """
    cache_key = _get_roundup_script_cache_key(story_scripts)
    cached = cache.get_json(cache_key)
    if cached:
        logger.info("Roundup script cache hit")
        return RoundupScript.model_validate(cached)

    logger.info(
        "Generating weekly roundup script from %d story scripts", len(story_scripts)
    )
    client = get_client()
    result = client.generate_roundup_script(story_scripts, tracker=tracker)
    cache.set_json(cache_key, result.model_dump(mode="json"))
    return result
