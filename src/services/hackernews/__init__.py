"""Hacker News API service package."""

# Models
from .models import Comment, Story

# Service
from .service import (
    fetch_comments,
    fetch_story,
    fetch_top_stories,
    fetch_weekly_stories,
)

__all__ = [
    # Models
    "Story",
    "Comment",
    # Service
    "fetch_top_stories",
    "fetch_weekly_stories",
    "fetch_story",
    "fetch_comments",
]
