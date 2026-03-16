"""HackerNews Podcast Agent — tools package."""

# Hacker News
from .hackernews import (
    Comment,
    Story,
    fetch_comments,
    fetch_story,
    fetch_top_stories,
    fetch_weekly_stories,
)

# Scraper
from .scraper import ArticleContent, scrape_article

# Summarizer
from .summarizer import (
    ArticleSummary,
    CommentsSummary,
    summarize_article,
    summarize_comments,
)

__all__ = [
    # Hacker News models
    "Story",
    "Comment",
    # Hacker News tools
    "fetch_top_stories",
    "fetch_weekly_stories",
    "fetch_story",
    "fetch_comments",
    # Scraper models
    "ArticleContent",
    # Scraper tools
    "scrape_article",
    # Summarizer models
    "ArticleSummary",
    "CommentsSummary",
    # Summarizer tools
    "summarize_article",
    "summarize_comments",
]
