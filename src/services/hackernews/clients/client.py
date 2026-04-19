"""Hacker News API client interface."""

from abc import ABC, abstractmethod

from src.services.hackernews.models import Comment, Story


class HackerNewsClient(ABC):
    """Abstract interface for Hacker News operations."""

    @abstractmethod
    def fetch_top_stories(self, count: int) -> list[Story]:
        """Fetch the current top N stories."""
        pass

    @abstractmethod
    def fetch_weekly_stories(self, count: int) -> list[Story]:
        """Fetch the top N stories from the last 7 days."""
        pass

    @abstractmethod
    def fetch_story(self, story_id: int) -> Story | None:
        """Fetch a single story by ID."""
        pass

    @abstractmethod
    def fetch_comments(self, story_id: int, max_depth: int) -> list[Comment]:
        """Fetch the comment tree for a story."""
        pass


def get_client() -> HackerNewsClient:
    """Return the appropriate HN client based on environment settings."""
    from src.config.settings import settings

    if settings.MOCK_HACKERNEWS_SERVICES:
        from src.services.hackernews.clients.mock_client import HackerNewsMockClient

        return HackerNewsMockClient()

    if settings.HN_CLIENT == "algolia":
        from src.services.hackernews.clients.algolia_client import (
            HackerNewsAlgoliaClient,
        )

        return HackerNewsAlgoliaClient()

    if settings.HN_CLIENT == "hybrid":
        from src.services.hackernews.clients.hybrid_client import HackerNewsHybridClient

        return HackerNewsHybridClient()

    from src.services.hackernews.clients.firebase_client import HackerNewsFirebaseClient

    return HackerNewsFirebaseClient()
