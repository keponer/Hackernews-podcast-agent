"""Integration tests for the Hybrid Hacker News client."""

import pytest

from src.services.hackernews.clients.hybrid_client import HackerNewsHybridClient
from src.services.hackernews.models import Comment, Story


@pytest.fixture
def hybrid_client() -> HackerNewsHybridClient:
    """Fixture to provide a HackerNewsHybridClient."""
    return HackerNewsHybridClient()


@pytest.mark.integration
def test_hybrid_fetch_top_stories(hybrid_client: HackerNewsHybridClient) -> None:
    """Verify hybrid client fetches top stories (from Firebase)."""
    stories = hybrid_client.fetch_top_stories(count=2)
    assert len(stories) == 2
    assert all(isinstance(s, Story) for s in stories)
    for story in stories:
        assert isinstance(story.id, int)


@pytest.mark.integration
def test_hybrid_fetch_weekly_stories(hybrid_client: HackerNewsHybridClient) -> None:
    """Verify hybrid client fetches weekly stories (from Algolia)."""
    stories = hybrid_client.fetch_weekly_stories(count=2)
    assert len(stories) == 2
    assert all(isinstance(s, Story) for s in stories)
    for story in stories:
        assert isinstance(story.id, int)


@pytest.mark.integration
def test_hybrid_fetch_story(hybrid_client: HackerNewsHybridClient) -> None:
    """Verify hybrid client fetches a single story (trying Algolia then Firebase)."""
    # ID 1
    story = hybrid_client.fetch_story(story_id=1)
    assert story is not None
    assert story.id == 1


@pytest.mark.integration
def test_hybrid_fetch_comments(hybrid_client: HackerNewsHybridClient) -> None:
    """Verify hybrid client fetches comments (from Firebase)."""
    # ID 1
    comments = hybrid_client.fetch_comments(story_id=1, max_depth=1)
    assert isinstance(comments, list)
    assert len(comments) > 0
    assert all(isinstance(c, Comment) for c in comments)
