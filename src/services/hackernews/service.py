"""Hacker News API fetch service.

Provides functions for fetching stories and comments from the
official Hacker News Firebase API (https://github.com/HackerNews/API).

Mock mode:
    Set ``MOCK_HACKERNEWS_SERVICES=true`` to return realistic stub data without
    making any network requests. Useful for local development and testing.
"""

from src.services.hackernews.clients.client import get_client
from src.services.hackernews.models import Comment, Story
from src.utils.cache import cache
from src.utils.logger import get_logger

logger = get_logger(__name__)


def fetch_top_stories(count: int = 10) -> list[Story]:
    """Fetch the top N stories from Hacker News.

    Returns mock data when ``MOCK_HACKERNEWS_SERVICES=true``, otherwise calls the
    live HN Firebase API.

    Documentation:
        HN top stories: https://github.com/HackerNews/API#new-top-and-best-stories

    Args:
        count: Number of top stories to fetch (1–500, default 10).

    Returns:
        List of Story objects, job postings filtered out.

    Raises:
        ValueError: If ``count`` is outside [1, 500].
        requests.HTTPError: If the HN API is unreachable (real mode only).
    """
    if not 1 <= count <= 500:
        logger.error("fetch_top_stories called with invalid count: %d", count)
        raise ValueError(f"count must be between 1 and 500, got {count}")

    logger.info("Fetching %d top stories from Hacker News", count)
    client = get_client()
    return client.fetch_top_stories(count)


def fetch_weekly_stories(count: int = 10) -> list[Story]:
    """Fetch the top N stories from the last 7 days.

    Returns mock data when ``MOCK_HACKERNEWS_SERVICES=true``, otherwise calls the
    live HN Firebase API (via the beststories endpoint filtered by time).

    Args:
        count: Number of weekly stories to fetch (1–500, default 10).

    Returns:
        List of Story objects, job postings filtered out, sorted by score.
    """
    if not 1 <= count <= 500:
        logger.error("fetch_weekly_stories called with invalid count: %d", count)
        raise ValueError(f"count must be between 1 and 500, got {count}")

    logger.info("Fetching %d weekly stories from Hacker News", count)
    client = get_client()
    return client.fetch_weekly_stories(count)


def fetch_story(story_id: int) -> Story | None:
    """Fetch details for a single Hacker News story by ID.

    Checks cache by story ID first. On a miss, retrieves from client
    and stores in cache with a 7-day TTL.

    Returns mock data when ``MOCK_HACKERNEWS_SERVICES=true``.

    Documentation:
        HN API items: https://github.com/HackerNews/API#items

    Args:
        story_id: The HN item ID of the story.

    Returns:
        Story object, or None if the item is unavailable/deleted/dead.
    """
    cache_key = f"hn:story:{story_id}"
    cached = cache.get_json(cache_key)
    if cached is not None:
        logger.info("HN story cache hit for ID: %d", story_id)
        return Story.model_validate(cached) if cached else None

    logger.info("Fetching story details for ID: %d", story_id)
    client = get_client()
    story = client.fetch_story(story_id)

    # Cache with 7-day TTL
    cache.set_json(
        cache_key,
        story.model_dump(mode="json") if story else None,
        ttl_seconds=7 * 24 * 3600,
    )
    return story


def fetch_comments(story_id: int, max_depth: int = 3) -> list[Comment]:
    """Fetch the comment tree for a Hacker News story.

    Checks cache by story ID and depth first. On a miss, retrieves
    from client and stores in cache with a 7-day TTL.

    Returns mock data when ``MOCK_HACKERNEWS_SERVICES=true``.

    Documentation:
        HN API items: https://github.com/HackerNews/API#items

    Args:
        story_id: The HN item ID of the story whose comments to fetch.
        max_depth: How many levels deep to recurse (default 3). Use 1 for
                   top-level comments only.

    Returns:
        List of Comment objects; each Comment may have nested ``.children``.

    Raises:
        ValueError: If ``max_depth`` is less than 1.
    """
    if max_depth < 1:
        logger.error("fetch_comments called with invalid max_depth: %d", max_depth)
        raise ValueError(f"max_depth must be >= 1, got {max_depth}")

    cache_key = f"hn:comments:{story_id}:{max_depth}"
    cached = cache.get_json(cache_key)
    if cached is not None:
        logger.info(
            "HN comments cache hit for ID: %d (max depth: %d)",
            story_id,
            max_depth,
        )
        return [Comment.model_validate(c) for c in cached]

    logger.info(
        "Fetching comment tree for story %d (max depth: %d)", story_id, max_depth
    )
    client = get_client()
    comments = client.fetch_comments(story_id, max_depth)

    # Cache with 7-day TTL
    cache.set_json(
        cache_key,
        [c.model_dump(mode="json") for c in comments],
        ttl_seconds=7 * 24 * 3600,
    )
    return comments
