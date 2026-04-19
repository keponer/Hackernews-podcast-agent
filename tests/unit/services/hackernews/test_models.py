"""Unit tests for Hacker News API domain models."""

import pytest

from src.services.hackernews.models import Comment, Story


def test_story_model_validation_success() -> None:
    """Test that a valid story dict from the HN API parses correctly."""
    api_data = {
        "id": 12345,
        "title": "A Great Story",
        "url": "https://example.com/great",
        "by": "pg",
        "score": 100,
        "time": 1700000000,
        "descendants": 42,
        "type": "story",
    }

    story = Story.model_validate(api_data)

    assert story.id == 12345
    assert story.title == "A Great Story"
    assert story.url == "https://example.com/great"
    assert story.author == "pg"  # mapped from 'by'
    assert story.score == 100
    assert story.time == 1700000000
    assert story.num_comments == 42  # mapped from 'descendants'
    assert story.story_type == "story"  # mapped from 'type'


def test_story_model_rejects_deleted() -> None:
    """Test that deleted items are rejected during validation."""
    api_data = {
        "id": 12345,
        "deleted": True,
        "type": "story",
        "title": "A Deleted Story",
    }

    with pytest.raises(ValueError, match="Item is deleted or dead"):
        Story.model_validate(api_data)


def test_story_model_rejects_dead() -> None:
    """Test that dead items are rejected during validation."""
    api_data = {
        "id": 12345,
        "dead": True,
        "type": "story",
        "title": "A Dead Story",
    }

    with pytest.raises(ValueError, match="Item is deleted or dead"):
        Story.model_validate(api_data)


def test_story_model_optional_fields_missing() -> None:
    """Test that optional fields default to None when missing."""
    api_data = {
        "id": 12345,
        "title": "Just a Title",
        # Missing by, url, score, time, descendants, type
    }

    story = Story.model_validate(api_data)

    assert story.id == 12345
    assert story.title == "Just a Title"
    assert story.url is None
    assert story.author is None
    assert story.score is None
    assert story.time is None
    assert story.num_comments is None
    assert story.story_type == "story"  # Default 'story'


def test_comment_model_validation_success() -> None:
    """Test that a valid comment dict from the HN API parses correctly."""
    api_data = {
        "id": 54321,
        "by": "commenter1",
        "text": "This is a comment.",
        "time": 1700000100,
        "parent": 12345,
        "type": "comment",
    }

    comment = Comment.model_validate(api_data)

    assert comment.id == 54321
    assert comment.author == "commenter1"  # mapped from 'by'
    assert comment.text == "This is a comment."
    assert comment.time == 1700000100
    assert comment.parent_id == 12345  # mapped from 'parent'
    assert comment.children == []


def test_comment_model_rejects_deleted() -> None:
    """Test that deleted comments are rejected during validation."""
    api_data = {
        "id": 54321,
        "deleted": True,
        "type": "comment",
    }

    with pytest.raises(ValueError, match="Item is deleted or dead"):
        Comment.model_validate(api_data)
