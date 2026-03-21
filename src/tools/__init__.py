"""HackerNews Podcast Agent — tools package."""

# Hacker News
# Scraper
from src.tools.scraper.models import ArticleContent
from src.tools.scraper.tools import scrape_article

# Scriptwriter
from src.tools.scriptwriter.models import PodcastScript, RoundupScript
from src.tools.scriptwriter.tools import generate_roundup_script, generate_story_script

# Summarizer
from src.tools.summarizer.models import ArticleSummary, CommentsSummary
from src.tools.summarizer.tools import summarize_article, summarize_comments

from .hackernews import (
    Comment,
    Story,
    fetch_comments,
    fetch_story,
    fetch_top_stories,
    fetch_weekly_stories,
)

__all__ = [
    # Hacker News
    "Comment",
    "Story",
    "fetch_comments",
    "fetch_story",
    "fetch_top_stories",
    "fetch_weekly_stories",
    # Scraper
    "ArticleContent",
    "scrape_article",
    # Scriptwriter
    "PodcastScript",
    "RoundupScript",
    "generate_story_script",
    "generate_roundup_script",
    # Summarizer
    "ArticleSummary",
    "CommentsSummary",
    "summarize_article",
    "summarize_comments",
]
