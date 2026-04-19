"""Integration tests for the Hacker News Firebase client."""

import pytest

from src.services.hackernews.clients.firebase_client import HackerNewsFirebaseClient
from src.services.hackernews.models import Comment, Story


@pytest.fixture
def firebase_client() -> HackerNewsFirebaseClient:
    """Fixture to provide a real HackerNewsFirebaseClient."""
    return HackerNewsFirebaseClient()


@pytest.mark.integration
def test_firebase_fetch_top_stories(firebase_client: HackerNewsFirebaseClient) -> None:
    """Test that fetch_top_stories hits the real Firebase API."""
    stories = firebase_client.fetch_top_stories(count=2)
    assert len(stories) == 2
    assert all(isinstance(s, Story) for s in stories)
    for story in stories:
        assert isinstance(story.id, int)
        assert isinstance(story.title, str)
        assert len(story.title) > 0


@pytest.mark.integration
def test_firebase_fetch_weekly_stories(
    firebase_client: HackerNewsFirebaseClient,
) -> None:
    """Test that fetch_weekly_stories hits the real Firebase API."""
    stories = firebase_client.fetch_weekly_stories(count=2)
    assert len(stories) == 2
    assert all(isinstance(s, Story) for s in stories)
    for story in stories:
        assert isinstance(story.id, int)
        assert isinstance(story.title, str)


@pytest.mark.integration
def test_firebase_fetch_story(firebase_client: HackerNewsFirebaseClient) -> None:
    """Test that fetch_story hits the real Firebase API for a known story."""
    # ID 1 is the first ever HN item.
    story = firebase_client.fetch_story(story_id=1)

    assert story is not None
    assert isinstance(story, Story)
    assert story.id == 1
    assert "Y Combinator" in story.title


@pytest.mark.integration
def test_firebase_fetch_comments(firebase_client: HackerNewsFirebaseClient) -> None:
    """Test that fetch_comments hits the real Firebase API for a known story."""
    # ID 1 has known comments.
    comments = firebase_client.fetch_comments(story_id=1, max_depth=1)

    assert isinstance(comments, list)
    assert len(comments) > 0
    assert all(isinstance(c, Comment) for c in comments)
    assert comments[0].parent_id == 1
