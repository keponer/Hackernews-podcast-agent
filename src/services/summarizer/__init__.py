"""Summarizer service package."""

# Models
from .models import ArticleSummary, CommentsSummary

# Service
from .service import summarize_article, summarize_comments

__all__ = [
    # Models
    "ArticleSummary",
    "CommentsSummary",
    # Service
    "summarize_article",
    "summarize_comments",
]
