import urllib.parse

import requests

from src.config.settings import settings
from src.services.scraper.clients.client import ScraperClient
from src.services.scraper.models import ArticleContent
from src.utils.logger import get_logger

logger = get_logger(__name__)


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

    def scrape(self, url: str) -> ArticleContent:
        if url.lower().endswith(".pdf"):
            return ArticleContent(url=url, error="URL points to a PDF file")

        # Substitute X/Twitter URLs
        url = self._substitute_twitter_url(url)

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
