"""Real LLM-powered implementation of SummarizerClient — stub for Commit 2.

Full implementation with local LLM calls will be added in Commit 3.
"""

from src.tools.summarizer.clients.client import SummarizerClient
from src.tools.summarizer.models import ArticleSummary, CommentsSummary


class SummarizerRealClient(SummarizerClient):
    """Calls the local LLM server to produce podcast-ready summaries.

    Configured via src/config/summarizer_settings.py (SUMMARY_* env vars).
    Set MOCK_SUMMARIZER_TOOLS=true to use the mock client instead.
    """

    def summarize_article(self, title: str, text: str) -> ArticleSummary:
        raise NotImplementedError("Real LLM client not yet implemented.")

    def summarize_comments(self, story_id: int, comments_text: str) -> CommentsSummary:
        raise NotImplementedError("Real LLM client not yet implemented.")
