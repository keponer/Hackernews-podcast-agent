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


@patch("src.services.scraper.clients.reader_client.requests.get")
def test_scrape_pdf_download_error(
    mock_get: MagicMock, client: ScraperReaderClient
) -> None:
    mock_get.side_effect = RequestException("Connection refused")

    result = client.scrape("http://example.com/file.pdf")

    assert isinstance(result, ArticleContent)
    assert result.url == "http://example.com/file.pdf"
    assert result.error is not None
    assert "PDF extraction failed" in result.error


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


@pytest.mark.parametrize(
    "input_url, expected_url",
    [
        ("https://x.com/user/status/123", "https://xcancel.com/user/status/123"),
        ("https://www.x.com/user/status/123", "https://xcancel.com/user/status/123"),
        ("https://twitter.com/user/status/123", "https://xcancel.com/user/status/123"),
        (
            "https://www.twitter.com/user/status/123",
            "https://xcancel.com/user/status/123",
        ),
        ("http://x.com/hello", "http://xcancel.com/hello"),
        (
            "https://example.com/article-about-x.com",
            "https://example.com/article-about-x.com",
        ),
    ],
)
def test_substitute_twitter_url(
    client: ScraperReaderClient, input_url: str, expected_url: str
) -> None:
    assert client._substitute_twitter_url(input_url) == expected_url


@patch("src.services.scraper.clients.reader_client.requests.get")
def test_scrape_twitter_url_substitution(
    mock_get: MagicMock, client: ScraperReaderClient
) -> None:
    mock_response = MagicMock()
    mock_response.text = "Tweet content"
    mock_response.headers = {"X-Title": "Tweet"}
    mock_response.raise_for_status.return_value = None
    mock_get.return_value = mock_response

    input_url = "https://x.com/some/tweet"
    result = client.scrape(input_url)

    assert result.url == "https://xcancel.com/some/tweet"
    expected_reader_url = (
        f"{settings.READER_URL.rstrip('/')}/https://xcancel.com/some/tweet"
    )
    mock_get.assert_called_once_with(
        expected_reader_url, headers={"X-Respond-With": "markdown"}, timeout=30
    )


def test_rewrite_arxiv_url(client: ScraperReaderClient) -> None:
    # Test typical PDF URLs
    assert (
        client._rewrite_arxiv_url("https://arxiv.org/pdf/2403.12345.pdf")
        == "https://arxiv.org/abs/2403.12345"
    )
    assert (
        client._rewrite_arxiv_url("https://arxiv.org/pdf/2403.12345")
        == "https://arxiv.org/abs/2403.12345"
    )
    # Test old style arXiv category PDF URL
    assert (
        client._rewrite_arxiv_url("https://arxiv.org/pdf/math/0102030.pdf")
        == "https://arxiv.org/abs/math/0102030"
    )
    # Test non-arxiv URLs remain unchanged
    assert (
        client._rewrite_arxiv_url("https://example.com/pdf/test.pdf")
        == "https://example.com/pdf/test.pdf"
    )


@patch("src.services.scraper.clients.reader_client.requests.get")
def test_scrape_pdf_locally_success(
    mock_get: MagicMock, client: ScraperReaderClient
) -> None:
    mock_response = MagicMock()
    mock_response.headers = {"Content-Length": "18"}
    mock_response.iter_content.return_value = [b"PDF-1.4 mock bytes"]
    mock_response.raise_for_status.return_value = None
    mock_get.return_value = mock_response

    # Mock pypdf.PdfReader
    mock_reader = MagicMock()
    mock_page = MagicMock()
    mock_page.extract_text.return_value = "Extracted text content from PDF page."
    mock_reader.pages = [mock_page]
    mock_reader.metadata.title = "Sample Document Title"

    with patch(
        "src.services.scraper.clients.reader_client.pypdf.PdfReader",
        return_value=mock_reader,
    ):
        result = client.scrape("http://example.com/document.pdf")

        assert isinstance(result, ArticleContent)
        assert result.url == "http://example.com/document.pdf"
        assert result.title == "Sample Document Title"
        assert result.text == "Extracted text content from PDF page."
        assert result.error is None
        mock_get.assert_called_once_with(
            "http://example.com/document.pdf", timeout=30, stream=True
        )


@patch("src.services.scraper.clients.reader_client.requests.get")
def test_scrape_pdf_locally_too_large(
    mock_get: MagicMock, client: ScraperReaderClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """PDFs larger than the size cap are rejected instead of buffered fully."""
    import src.services.scraper.clients.reader_client as reader_module

    monkeypatch.setattr(reader_module, "_MAX_PDF_BYTES", 10)

    mock_response = MagicMock()
    mock_response.headers = {}
    mock_response.iter_content.return_value = [b"0123456789ABCDEF"]
    mock_response.raise_for_status.return_value = None
    mock_get.return_value = mock_response

    result = client.scrape("http://example.com/huge.pdf")

    assert isinstance(result, ArticleContent)
    assert result.error is not None
    assert "maximum allowed size" in result.error
