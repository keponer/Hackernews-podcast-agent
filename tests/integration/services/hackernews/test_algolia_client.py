"""Integration tests for the Hacker News Algolia client."""

import pytest

from src.services.hackernews.clients.algolia_client import HackerNewsAlgoliaClient
from src.services.hackernews.models import Story


@pytest.fixture
def algolia_client() -> HackerNewsAlgoliaClient:
    """Fixture to provide a real HackerNewsAlgoliaClient."""
    return HackerNewsAlgoliaClient()


@pytest.mark.integration
def test_algolia_fetch_weekly_stories(algolia_client: HackerNewsAlgoliaClient) -> None:
    """Test that fetch_weekly_stories hits the real Algolia API."""
    stories = algolia_client.fetch_weekly_stories(count=2)
    assert len(stories) == 2
    assert all(isinstance(s, Story) for s in stories)
    for story in stories:
        assert isinstance(story.id, int)
        assert isinstance(story.title, str)


@pytest.mark.integration
def test_algolia_fetch_story(algolia_client: HackerNewsAlgoliaClient) -> None:
    """Test that fetch_story hits the real Algolia API for a known story."""
    # ID 1 is the first ever HN item.
    story = algolia_client.fetch_story(story_id=1)

    assert story is not None
    assert isinstance(story, Story)
    assert story.id == 1
    # Algolia items endpoint might return slightly different title than Firebase
    # but it should contain the key phrase.
    assert "Y Combinator" in story.title


@pytest.mark.integration
def test_algolia_fetch_top_stories_raises(
    algolia_client: HackerNewsAlgoliaClient,
) -> None:
    """Test that fetch_top_stories raises NotImplementedError for Algolia."""
    with pytest.raises(NotImplementedError):
        algolia_client.fetch_top_stories(count=2)


@pytest.mark.integration
def test_algolia_fetch_comments_raises(algolia_client: HackerNewsAlgoliaClient) -> None:
    """Test that fetch_comments raises NotImplementedError for Algolia."""
    with pytest.raises(NotImplementedError):
        algolia_client.fetch_comments(story_id=1, max_depth=1)
