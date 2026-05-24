"""Unit tests for summarize_article and summarize_comments service functions."""

from unittest.mock import MagicMock, patch

from src.services.summarizer.models import ArticleSummary, CommentsSummary
from src.services.summarizer.service import summarize_article, summarize_comments


@patch("src.services.summarizer.service.get_client")
def test_summarize_article_delegates_to_client(mock_get_client: MagicMock) -> None:
    mock_client = MagicMock()
    mock_result = ArticleSummary(
        title="T",
        hook="H",
        key_points=["a", "b", "c"],
        summary="S",
    )
    mock_client.summarize_article.return_value = mock_result
    mock_get_client.return_value = mock_client

    result = summarize_article(title="T", text="Full text.")

    mock_get_client.assert_called_once()
    mock_client.summarize_article.assert_called_once_with(
        "T", "Full text.", story_id=None, tracker=None
    )
    assert result == mock_result


@patch("src.services.summarizer.service.get_client")
def test_summarize_article_returns_article_summary(
    mock_get_client: MagicMock,
) -> None:
    mock_client = MagicMock()
    mock_client.summarize_article.return_value = ArticleSummary(
        title="T", hook="H", key_points=["a"], summary="S"
    )
    mock_get_client.return_value = mock_client

    result = summarize_article(title="T", text="X")

    assert isinstance(result, ArticleSummary)


@patch("src.services.summarizer.service.get_client")
def test_summarize_comments_delegates_to_client(mock_get_client: MagicMock) -> None:
    mock_client = MagicMock()
    mock_result = CommentsSummary(
        story_id=42,
        total_comments_analyzed=10,
        key_insights=["a", "b", "c"],
        notable_perspectives=["x", "y"],
        summary="S",
    )
    mock_client.summarize_comments.return_value = mock_result
    mock_get_client.return_value = mock_client

    result = summarize_comments(story_id=42, comments_text="comments")

    mock_get_client.assert_called_once()
    mock_client.summarize_comments.assert_called_once_with(42, "comments", tracker=None)
    assert result == mock_result


@patch("src.services.summarizer.service.get_client")
def test_summarize_comments_returns_comments_summary(
    mock_get_client: MagicMock,
) -> None:
    mock_client = MagicMock()
    mock_client.summarize_comments.return_value = CommentsSummary(
        story_id=1,
        total_comments_analyzed=5,
        key_insights=["a"],
        notable_perspectives=["b"],
        summary="S",
    )
    mock_get_client.return_value = mock_client

    result = summarize_comments(story_id=1, comments_text="x")

    assert isinstance(result, CommentsSummary)
