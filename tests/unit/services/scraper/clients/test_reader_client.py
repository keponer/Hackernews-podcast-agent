from unittest.mock import MagicMock, patch

import pytest
from requests.exceptions import RequestException, Timeout

from src.config.settings import settings
from src.services.scraper.clients.reader_client import ScraperReaderClient
from src.services.scraper.models import ArticleContent


@pytest.fixture
def client() -> ScraperReaderClient:
    return ScraperReaderClient()


@patch("src.services.scraper.clients.reader_client.requests.get")
def test_scrape_success(mock_get: MagicMock, client: ScraperReaderClient) -> None:
    mock_response = MagicMock()
    mock_response.text = "# Sample Title\n\nThis is a sample text."
    mock_response.headers = {"X-Title": "Sample Title"}
    mock_response.raise_for_status.return_value = None
    mock_get.return_value = mock_response

    result = client.scrape("http://example.com")

    assert isinstance(result, ArticleContent)
    assert result.url == "http://example.com"
    assert result.title == "Sample Title"
    assert "sample text" in result.text
    assert result.error is None

    expected_url = f"{settings.READER_URL.rstrip('/')}/http://example.com"
    mock_get.assert_called_once_with(
        expected_url, headers={"X-Respond-With": "markdown"}, timeout=30
    )


def test_scrape_pdf_error(client: ScraperReaderClient) -> None:
    result = client.scrape("http://example.com/file.pdf")

    assert isinstance(result, ArticleContent)
    assert result.url == "http://example.com/file.pdf"
    assert result.error == "URL points to a PDF file"


@patch("src.services.scraper.clients.reader_client.requests.get")
def test_scrape_timeout(mock_get: MagicMock, client: ScraperReaderClient) -> None:
    mock_get.side_effect = Timeout("Timeout")

    result = client.scrape("http://example.com")

    assert result.url == "http://example.com"
    assert result.error is not None
    assert "Timeout" in result.error


@patch("src.services.scraper.clients.reader_client.requests.get")
def test_scrape_request_exception(
    mock_get: MagicMock, client: ScraperReaderClient
) -> None:
    mock_get.side_effect = RequestException("Connection Error")

    result = client.scrape("http://example.com")

    assert result.url == "http://example.com"
    assert result.error is not None
    assert "Connection Error" in result.error


@patch("src.services.scraper.clients.reader_client.requests.get")
def test_scrape_empty_text(mock_get: MagicMock, client: ScraperReaderClient) -> None:
    mock_response = MagicMock()
    mock_response.text = ""
    mock_response.headers = {}
    mock_response.raise_for_status.return_value = None
    mock_get.return_value = mock_response

    result = client.scrape("http://example.com")

    assert result.url == "http://example.com"
    assert result.error is not None
    assert "No article text extracted from reader" in result.error
