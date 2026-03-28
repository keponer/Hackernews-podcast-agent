"""Integration tests for the Scraper Tool."""

import pytest

from src.tools.scraper.models import ArticleContent
from src.tools.scraper.tools import scrape_article


@pytest.mark.integration
def test_scrape_article_integration() -> None:
    """Test that scrape_article hits the real Jina Reader API
    and returns ArticleContent."""
    # We use a known stable URL to test the scraping functionality
    url = "https://example.com"
    result = scrape_article.invoke({"url": url})

    assert isinstance(result, ArticleContent)
    assert result.error is None
    assert result.url == url
    assert isinstance(result.title, str)
    assert isinstance(result.text, str)
    assert len(result.text) > 0
    assert "Example Domain" in result.text or "Example Domain" in result.title


@pytest.mark.integration
def test_scrape_article_timeout_or_error_integration() -> None:
    """Test that scrape_article handles invalid URLs gracefully
    by returning an error string in the model."""
    url = "not-a-url://test"
    result = scrape_article.invoke({"url": url})

    assert isinstance(result, ArticleContent)
    assert result.error is not None
    assert "Failed to fetch URL" in result.error or "Timeout" in result.error
