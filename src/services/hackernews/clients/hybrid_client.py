"""Hybrid implementation of the Hacker News API client."""

from src.services.hackernews.clients.algolia_client import HackerNewsAlgoliaClient
from src.services.hackernews.clients.client import HackerNewsClient
from src.services.hackernews.clients.firebase_client import HackerNewsFirebaseClient
from src.services.hackernews.models import Comment, Story
from src.utils.logger import get_logger

logger = get_logger(__name__)


class HackerNewsHybridClient(HackerNewsClient):
    """Client that combines Algolia (for search/weekly) and Firebase (for real-time)."""

    def __init__(self) -> None:
        self.firebase = HackerNewsFirebaseClient()
        self.algolia = HackerNewsAlgoliaClient()
        logger.info("Initialized HackerNewsHybridClient")

    def fetch_top_stories(self, count: int) -> list[Story]:
        """Fetch top stories from Firebase (real-time source of truth)."""
        logger.info("HybridClient: fetching top stories from Firebase")
        return self.firebase.fetch_top_stories(count)

    def fetch_weekly_stories(self, count: int) -> list[Story]:
        """Fetch weekly stories from Algolia (efficient time-based filtering)."""
        logger.info("HybridClient: fetching weekly stories from Algolia")
        return self.algolia.fetch_weekly_stories(count)

    def fetch_story(self, story_id: int) -> Story | None:
        """Fetch a single story. Prefer Algolia for speed, fallback to Firebase."""
        logger.info("HybridClient: fetching story %d (trying Algolia first)", story_id)
        story = self.algolia.fetch_story(story_id)
        if story:
            return story

        logger.info(
            "HybridClient: story %d not found in Algolia, falling back to Firebase",
            story_id,
        )
        return self.firebase.fetch_story(story_id)

    def fetch_comments(self, story_id: int, max_depth: int) -> list[Comment]:
        """Fetch comments from Firebase (supports full hierarchical trees)."""
        logger.info(
            "HybridClient: fetching comments for story %d from Firebase", story_id
        )
        return self.firebase.fetch_comments(story_id, max_depth)
