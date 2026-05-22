"""Integration tests for the Scraper Service."""

import pytest

from src.services.scraper.models import ArticleContent
from src.services.scraper.service import scrape_article


@pytest.mark.integration
def test_scrape_article_integration() -> None:
    """Test that scrape_article hits the real Jina Reader API
    and returns ArticleContent."""
    # We use a known stable URL to test the scraping functionality
    url = "https://example.com"
    result = scrape_article(url=url)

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
    result = scrape_article(url=url)

    assert isinstance(result, ArticleContent)
    assert result.error is not None
    assert "Failed to fetch URL" in result.error or "Timeout" in result.error


@pytest.mark.integration
def test_scrape_arxiv_pdf_rewriting_integration() -> None:
    """Test that scraping an arXiv PDF URL rewrites it and successfully scrapes it."""
    # We use a real arXiv PDF URL that is stable
    url = "https://arxiv.org/pdf/2403.12345.pdf"
    result = scrape_article(url=url)

    assert isinstance(result, ArticleContent)
    assert result.error is None
    # Check that it was rewritten to the abstract page
    assert result.url == "https://arxiv.org/abs/2403.12345"
    assert isinstance(result.title, str)
    assert isinstance(result.text, str)
    assert len(result.text) > 0
    assert "2403.12345" in result.text


@pytest.mark.integration
def test_scrape_pdf_locally_integration() -> None:
    """Test that scraping a real PDF URL downloads and parses it locally."""
    # A public, small, stable PDF file
    url = "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"
    result = scrape_article(url=url)

    assert isinstance(result, ArticleContent)
    assert result.error is None
    assert result.url == url
    assert isinstance(result.title, str)
    # The W3 dummy PDF contains "Dummy PDF file"
    assert "dummy" in result.text.lower() or "dummy" in result.title.lower()
