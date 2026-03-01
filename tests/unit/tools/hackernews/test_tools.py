"""Unit tests for Hacker News API tools."""

import os
from collections.abc import Generator
from unittest.mock import patch

import pytest

from src.tools.hackernews.models import Comment, Story
from src.tools.hackernews.tools import (
    fetch_comments,
    fetch_story,
    fetch_top_stories,
    fetch_weekly_stories,
)


@pytest.fixture(autouse=True)
def enable_mock_mode() -> Generator[None, None, None]:
    """Ensure all tests in this file run with MOCK_HACKERNEWS_TOOLS enabled."""
    with patch.dict(os.environ, {"MOCK_HACKERNEWS_TOOLS": "true"}):
        from src.config.settings import settings

        # We must also mock the internal settings object since it's already instantiated
        with patch.object(settings, "MOCK_HACKERNEWS_TOOLS", True):
            yield


def test_fetch_top_stories_mock() -> None:
    """Test that fetch_top_stories returns valid mock Story objects."""
    # Test default count (10)
    stories = fetch_top_stories.invoke({})
    assert len(stories) == 10
    assert all(isinstance(s, Story) for s in stories)

    # Test custom count
    stories_custom = fetch_top_stories.invoke({"count": 3})
    assert len(stories_custom) == 3

    # Stories should be sorted descending by score in real life, but the mock
    # currently returns them in a fixed order with descending scores.
    assert stories_custom[0].score is not None
    assert stories_custom[1].score is not None
    assert stories_custom[0].score >= stories_custom[1].score


def test_fetch_top_stories_limits() -> None:
    """Test that fetch_top_stories validates the count limits."""
    with pytest.raises(ValueError, match="count must be between 1 and 500"):
        fetch_top_stories.invoke({"count": 0})

    with pytest.raises(ValueError, match="count must be between 1 and 500"):
        fetch_top_stories.invoke({"count": 501})


def test_fetch_weekly_stories_mock() -> None:
    """Test that fetch_weekly_stories returns valid mock Story objects."""
    stories = fetch_weekly_stories.invoke({"count": 5})
    assert len(stories) == 5
    assert all(isinstance(s, Story) for s in stories)
    # The mock returns slightly offset data for weekly vs top
    assert stories[0].id != fetch_top_stories.invoke({"count": 1})[0].id


def test_fetch_weekly_stories_limits() -> None:
    """Test that fetch_weekly_stories validates the count limits."""
    with pytest.raises(ValueError, match="count must be between 1 and 500"):
        fetch_weekly_stories.invoke({"count": 0})


def test_fetch_story_mock() -> None:
    """Test that fetch_story returns a valid mock Story."""
    story = fetch_story.invoke({"story_id": 12345})

    assert story is not None
    assert isinstance(story, Story)
    assert story.id == 40000005  # Based on the mod 10 logic in mock
    assert story.title is not None
    assert story.url is None


def test_fetch_comments_mock() -> None:
    """Test that fetch_comments returns valid mock Comment objects."""
    comments = fetch_comments.invoke({"story_id": 12345, "max_depth": 2})

    assert len(comments) == 5
    assert all(isinstance(c, Comment) for c in comments)
    assert comments[0].parent_id == 12345


def test_fetch_comments_limits() -> None:
    """Test that fetch_comments validates the max_depth limit."""
    with pytest.raises(ValueError, match="max_depth must be >= 1"):
        fetch_comments.invoke({"story_id": 12345, "max_depth": 0})
