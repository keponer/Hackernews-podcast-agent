import pytest
from pydantic import ValidationError

from src.services.scraper.models import ArticleContent


def test_article_content_valid() -> None:
    """Test successful instantiation with all fields."""
    article = ArticleContent(
        url="https://example.com/article",
        title="Test Article",
        text="This is a test article.",
        author="John Doe",
        published_date="2023-10-27",
    )
    assert article.url == "https://example.com/article"
    assert article.title == "Test Article"
    assert article.text == "This is a test article."
    assert article.author == "John Doe"
    assert article.published_date == "2023-10-27"
    assert article.error is None


def test_article_content_minimal() -> None:
    """Test successful instantiation with minimal fields."""
    article = ArticleContent(url="https://example.com/article")
    assert article.url == "https://example.com/article"
    assert article.title == ""
    assert article.text == ""
    assert article.author is None
    assert article.published_date is None
    assert article.error is None


def test_article_content_with_error() -> None:
    """Test successful instantiation when representing an error."""
    article = ArticleContent(
        url="https://example.com/bad",
        error="Paywall detected or URL is PDF",
    )
    assert article.url == "https://example.com/bad"
    assert article.title == ""
    assert article.text == ""
    assert article.error == "Paywall detected or URL is PDF"


def test_article_content_missing_url() -> None:
    """Test that URL is a required field."""
    with pytest.raises(ValidationError):
        ArticleContent()  # type: ignore
