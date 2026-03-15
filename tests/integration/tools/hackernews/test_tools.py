"""Integration tests for Hacker News API tools."""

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
def disable_mock_mode() -> Generator[None, None, None]:
    """Ensure all tests in this file run with MOCK_HACKERNEWS_TOOLS disabled to hit the real API."""
    with patch.dict(os.environ, {"MOCK_HACKERNEWS_TOOLS": "false"}):
        from src.config.settings import settings

        # We must also mock the internal settings object since it's already instantiated
        with patch.object(settings, "MOCK_HACKERNEWS_TOOLS", False):
            yield


@pytest.mark.integration
def test_fetch_top_stories_integration() -> None:
    """Test that fetch_top_stories hits the real API and returns Story objects."""
    stories = fetch_top_stories.invoke({"count": 2})
    assert len(stories) == 2
    assert all(isinstance(s, Story) for s in stories)
    # The real API should return stories with IDs and titles
    for story in stories:
        assert isinstance(story.id, int)
        assert isinstance(story.title, str)
        assert len(story.title) > 0


@pytest.mark.integration
def test_fetch_weekly_stories_integration() -> None:
    """Test that fetch_weekly_stories hits the real API and returns Story objects."""
    stories = fetch_weekly_stories.invoke({"count": 2})
    assert len(stories) == 2
    assert all(isinstance(s, Story) for s in stories)
    for story in stories:
        assert isinstance(story.id, int)
        assert isinstance(story.title, str)


@pytest.mark.integration
def test_fetch_story_integration() -> None:
    """Test that fetch_story hits the real API for a known story."""
    # We use a known old story ID that is unlikely to change or be deleted
    # ID 1 is the first ever HN item. It's a valid story.
    story = fetch_story.invoke({"story_id": 1})

    assert story is not None
    assert isinstance(story, Story)
    assert story.id == 1
    assert "Y Combinator" in story.title


@pytest.mark.integration
def test_fetch_comments_integration() -> None:
    """Test that fetch_comments hits the real API for a known story with comments."""
    # ID 1 has known comments.
    comments = fetch_comments.invoke({"story_id": 1, "max_depth": 1})
    
    assert isinstance(comments, list)
    assert len(comments) > 0
    assert all(isinstance(c, Comment) for c in comments)
    assert comments[0].parent_id == 1
