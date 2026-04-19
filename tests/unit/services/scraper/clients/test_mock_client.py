"""Unit tests for Scraper Mock Client."""

from src.services.scraper.clients.mock_client import ScraperMockClient


def test_mock_client_success() -> None:
    client = ScraperMockClient()
    article = client.scrape("https://example.com/good")
    assert article.url == "https://example.com/good"
    assert article.title == "Mock Article Title"
    assert "mock article body" in article.text
    assert article.error is None


def test_mock_client_paywall() -> None:
    client = ScraperMockClient()
    article = client.scrape("https://example.com/paywall-article")
    assert article.error == "Paywall detected"


def test_mock_client_pdf() -> None:
    client = ScraperMockClient()
    article = client.scrape("https://example.com/document.pdf")
    assert article.error == "URL points to a PDF file"
