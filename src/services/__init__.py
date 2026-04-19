"""HackerNews Podcast Agent — services package."""

# Hacker News
# Scraper
from src.services.scraper.models import ArticleContent
from src.services.scraper.service import scrape_article

# Scriptwriter
from src.services.scriptwriter.models import PodcastScript, RoundupScript
from src.services.scriptwriter.service import (
    generate_roundup_script,
    generate_story_script,
)

# Summarizer
from src.services.summarizer.models import ArticleSummary, CommentsSummary
from src.services.summarizer.service import summarize_article, summarize_comments

# TTS
from src.services.tts.models import AudioFile
from src.services.tts.service import generate_roundup_audio, generate_story_audio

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
    # TTS
    "AudioFile",
    "generate_story_audio",
    "generate_roundup_audio",
]
