"""Unit tests for Scraper Real Client."""

from unittest.mock import MagicMock, patch

from requests.exceptions import RequestException, Timeout

from src.tools.scraper.clients.real_client import ScraperRealClient


@patch("src.tools.scraper.clients.real_client.requests.get")
def test_real_client_success(mock_get: MagicMock) -> None:
    mock_response = MagicMock()
    mock_response.headers = {"Content-Type": "text/html"}
    mock_response.text = (
        "<html><head><title>Test Title</title></head><body><article>"
        "<p>First paragraph.</p><p>Second paragraph.</p></article></body></html>"
    )
    mock_get.return_value = mock_response

    client = ScraperRealClient()
    article = client.scrape("https://example.com")

    mock_get.assert_called_once()
    assert article.title == "Test Title"
    assert article.text == "First paragraph.\n\nSecond paragraph."
    assert article.error is None


@patch("src.tools.scraper.clients.real_client.requests.get")
def test_real_client_fallback_paragraphs(mock_get: MagicMock) -> None:
    mock_response = MagicMock()
    mock_response.headers = {"Content-Type": "text/html"}
    mock_response.text = (
        "<html><head><title>Test Title</title></head>"
        "<body><p>Only paragraph.</p></body></html>"
    )
    mock_get.return_value = mock_response

    client = ScraperRealClient()
    article = client.scrape("https://example.com")

    assert article.text == "Only paragraph."
    assert article.error is None


@patch("src.tools.scraper.clients.real_client.requests.get")
def test_real_client_timeout(mock_get: MagicMock) -> None:
    mock_get.side_effect = Timeout("Request timed out")

    client = ScraperRealClient()
    article = client.scrape("https://example.com")

    assert article.error == "Timeout fetching URL"


@patch("src.tools.scraper.clients.real_client.requests.get")
def test_real_client_request_exception(mock_get: MagicMock) -> None:
    mock_get.side_effect = RequestException("Connection error")

    client = ScraperRealClient()
    article = client.scrape("https://example.com")

    assert article.error is not None
    assert "Failed to fetch URL" in article.error


@patch("src.tools.scraper.clients.real_client.requests.get")
def test_real_client_pdf_header(mock_get: MagicMock) -> None:
    mock_response = MagicMock()
    mock_response.headers = {"Content-Type": "application/pdf"}
    mock_get.return_value = mock_response

    client = ScraperRealClient()
    article = client.scrape("https://example.com/file")

    assert article.error == "URL points to a PDF file"


def test_real_client_pdf_url() -> None:
    # Should not even call requests.get
    client = ScraperRealClient()
    article = client.scrape("https://example.com/file.pdf")
    assert article.error == "URL points to a PDF file"


@patch("src.tools.scraper.clients.real_client.requests.get")
def test_real_client_no_text(mock_get: MagicMock) -> None:
    mock_response = MagicMock()
    mock_response.headers = {"Content-Type": "text/html"}
    mock_response.text = (
        "<html><head><title>Test Title</title></head>"
        "<body><div>No paragraphs here</div></body></html>"
    )
    mock_get.return_value = mock_response

    client = ScraperRealClient()
    article = client.scrape("https://example.com")

    assert article.title == "Test Title"
    assert article.error == "Could not extract article text"
