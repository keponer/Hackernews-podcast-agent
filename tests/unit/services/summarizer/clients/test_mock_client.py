"""Unit tests for SummarizerMockClient."""

from src.services.summarizer.clients.mock_client import SummarizerMockClient
from src.services.summarizer.models import ArticleSummary, CommentsSummary


class TestSummarizerMockClientArticle:
    def test_returns_article_summary(self) -> None:
        client = SummarizerMockClient()
        result = client.summarize_article(title="Test Title", text="Test text.")

        assert isinstance(result, ArticleSummary)

    def test_preserves_title(self) -> None:
        client = SummarizerMockClient()
        result = client.summarize_article(title="My Article", text="Some text.")

        assert result.title == "My Article"

    def test_hook_is_non_empty_string(self) -> None:
        client = SummarizerMockClient()
        result = client.summarize_article(title="T", text="X")

        assert isinstance(result.hook, str)
        assert len(result.hook) > 0

    def test_key_points_is_non_empty_list(self) -> None:
        client = SummarizerMockClient()
        result = client.summarize_article(title="T", text="X")

        assert isinstance(result.key_points, list)
        assert len(result.key_points) >= 1
        assert all(isinstance(p, str) for p in result.key_points)

    def test_summary_is_non_empty_string(self) -> None:
        client = SummarizerMockClient()
        result = client.summarize_article(title="T", text="X")

        assert isinstance(result.summary, str)
        assert len(result.summary) > 0


class TestSummarizerMockClientComments:
    def test_returns_comments_summary(self) -> None:
        client = SummarizerMockClient()
        result = client.summarize_comments(story_id=42, comments_text="Some comments.")

        assert isinstance(result, CommentsSummary)

    def test_preserves_story_id(self) -> None:
        client = SummarizerMockClient()
        result = client.summarize_comments(story_id=1234, comments_text="Comments.")

        assert result.story_id == 1234

    def test_total_comments_analyzed_is_non_negative(self) -> None:
        client = SummarizerMockClient()
        result = client.summarize_comments(story_id=1, comments_text="x")

        assert result.total_comments_analyzed >= 0

    def test_key_insights_non_empty(self) -> None:
        client = SummarizerMockClient()
        result = client.summarize_comments(story_id=1, comments_text="x")

        assert isinstance(result.key_insights, list)
        assert len(result.key_insights) >= 1

    def test_notable_perspectives_non_empty(self) -> None:
        client = SummarizerMockClient()
        result = client.summarize_comments(story_id=1, comments_text="x")

        assert isinstance(result.notable_perspectives, list)
        assert len(result.notable_perspectives) >= 1

    def test_summary_non_empty(self) -> None:
        client = SummarizerMockClient()
        result = client.summarize_comments(story_id=1, comments_text="x")

        assert isinstance(result.summary, str)
        assert len(result.summary) > 0
