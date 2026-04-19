"""Unit tests for the Scraper Service."""

from unittest.mock import MagicMock, patch

from src.services.scraper.models import ArticleContent
from src.services.scraper.service import scrape_article


@patch("src.services.scraper.service.get_client")
def test_scrape_article_success(mock_get_client: MagicMock) -> None:
    # Arrange
    mock_client = MagicMock()
    mock_article = ArticleContent(
        url="https://example.com",
        title="Test Title",
        text="Test content",
    )
    mock_client.scrape.return_value = mock_article
    mock_get_client.return_value = mock_client

    # Act
    result = scrape_article(url="https://example.com")

    # Assert
    mock_get_client.assert_called_once()
    mock_client.scrape.assert_called_once_with("https://example.com")
    assert result == mock_article


@patch("src.services.scraper.service.get_client")
def test_scrape_article_error(mock_get_client: MagicMock) -> None:
    # Arrange
    mock_client = MagicMock()
    mock_article = ArticleContent(
        url="https://example.com.pdf",
        error="URL points to a PDF file",
    )
    mock_client.scrape.return_value = mock_article
    mock_get_client.return_value = mock_client

    # Act
    result = scrape_article(url="https://example.com.pdf")

    # Assert
    mock_get_client.assert_called_once()
    mock_client.scrape.assert_called_once_with("https://example.com.pdf")
    assert result.error == "URL points to a PDF file"
