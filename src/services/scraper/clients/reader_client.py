import io
import urllib.parse
from pathlib import Path

import pypdf
import requests

from src.config.settings import settings
from src.services.scraper.clients.client import ScraperClient
from src.services.scraper.models import ArticleContent
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Upper bound for PDFs downloaded locally for text extraction. Anything
# larger is rejected instead of being buffered wholly in memory.
_MAX_PDF_BYTES = 25 * 1024 * 1024


class ScraperReaderClient(ScraperClient):
    """Implementation for scraping web pages via the Jina AI Reader service."""

    def _substitute_twitter_url(self, url: str) -> str:
        """Replace twitter.com or x.com domains with xcancel.com."""
        try:
            parsed = urllib.parse.urlparse(url)
            netloc_lower = parsed.netloc.lower()
            if netloc_lower in ("x.com", "www.x.com", "twitter.com", "www.twitter.com"):
                parsed = parsed._replace(netloc="xcancel.com")
                return urllib.parse.urlunparse(parsed)
            return url
        except Exception as e:
            logger.warning("Failed to parse URL for substitution: %s", e)
            return url

    def _rewrite_arxiv_url(self, url: str) -> str:
        """Replace arXiv PDF URLs with abstract HTML pages to facilitate scraping."""
        try:
            parsed = urllib.parse.urlparse(url)
            if "arxiv.org" in parsed.netloc.lower():
                path = parsed.path
                if path.startswith("/pdf/"):
                    path = path.replace("/pdf/", "/abs/", 1)
                if path.endswith(".pdf"):
                    path = path[:-4]
                parsed = parsed._replace(path=path)
                return urllib.parse.urlunparse(parsed)
            return url
        except Exception as e:
            logger.warning("Failed to parse arXiv URL for substitution: %s", e)
            return url

    def _scrape_pdf_locally(self, url: str) -> ArticleContent:
        """Download and extract text from a PDF file locally using pypdf."""
        try:
            logger.info("Downloading PDF: %s", url)
            response = requests.get(url, timeout=30, stream=True)
            response.raise_for_status()

            content_length = response.headers.get("Content-Length")
            if content_length is not None:
                try:
                    if int(content_length) > _MAX_PDF_BYTES:
                        return ArticleContent(
                            url=url, error="PDF exceeds maximum allowed size (25 MB)"
                        )
                except (TypeError, ValueError):
                    pass  # malformed header; the streaming cap below still applies

            chunks: list[bytes] = []
            total_bytes = 0
            for chunk in response.iter_content(chunk_size=64 * 1024):
                total_bytes += len(chunk)
                if total_bytes > _MAX_PDF_BYTES:
                    return ArticleContent(
                        url=url, error="PDF exceeds maximum allowed size (25 MB)"
                    )
                chunks.append(chunk)

            # Use pypdf to extract text
            pdf_file = io.BytesIO(b"".join(chunks))
            reader = pypdf.PdfReader(pdf_file)

            text_parts = []
            # Read first N pages to avoid massive text (e.g. limit to 15 pages)
            max_pages = 15
            num_pages = len(reader.pages)
            pages_to_read = min(num_pages, max_pages)

            for i in range(pages_to_read):
                page_text = reader.pages[i].extract_text()
                if page_text:
                    text_parts.append(page_text)

            text = "\n\n".join(text_parts).strip()

            if not text:
                return ArticleContent(url=url, error="PDF contains no extractable text")

            # Attempt to get document title from metadata
            title = ""
            if reader.metadata and reader.metadata.title:
                title = reader.metadata.title
            if not title:
                # Fallback to filename slug
                parsed = urllib.parse.urlparse(url)
                title = (
                    Path(parsed.path).stem.replace("-", " ").replace("_", " ").title()
                )

            logger.info(
                "Successfully extracted %d characters from PDF %s", len(text), url
            )
            return ArticleContent(url=url, title=title, text=text)

        except Exception as e:
            logger.error("Failed to scrape PDF locally %s: %s", url, e)
            return ArticleContent(url=url, error=f"PDF extraction failed: {str(e)}")

    def scrape(self, url: str) -> ArticleContent:
        # Substitute X/Twitter URLs
        url = self._substitute_twitter_url(url)

        # Substitute arXiv PDF URLs with abstract pages
        url = self._rewrite_arxiv_url(url)

        if url.lower().endswith(".pdf"):
            return self._scrape_pdf_locally(url)

        # Construct the reader url (e.g., http://localhost:3000/https://google.com)
        base_url = settings.READER_URL.rstrip("/")
        reader_url = f"{base_url}/{url}"

        try:
            headers = {
                "X-Respond-With": "markdown",
            }
            logger.info("Scraping URL via Jina Reader: %s", reader_url)
            response = requests.get(reader_url, headers=headers, timeout=30)
            response.raise_for_status()

            text = response.text.strip()
            logger.info(
                "Successfully scraped %d characters from %s (Status: %d)",
                len(text),
                url,
                response.status_code,
            )

            # Extract title from headers (if provided) or from first markdown header
            title = response.headers.get("X-Title", "")
            if not title:
                for line in text.split("\n"):
                    if line.startswith("# "):
                        title = line[2:].strip()
                        break

            if not text:
                logger.error("Scrape %s failed: No text extracted from reader", url)
                return ArticleContent(
                    url=url, title=title, error="No article text extracted from reader"
                )

            return ArticleContent(url=url, title=title, text=text)

        except requests.exceptions.Timeout:
            logger.error("Scraping %s failed: Timeout fetching URL from reader", url)
            return ArticleContent(url=url, error="Timeout fetching URL")
        except requests.exceptions.RequestException as e:
            logger.error(
                "Scraping %s failed to fetch URL from reader (Status: %s): %s",
                url,
                getattr(e.response, "status_code", "N/A"),
                e,
            )
            return ArticleContent(url=url, error=f"Failed to fetch URL: {str(e)}")
