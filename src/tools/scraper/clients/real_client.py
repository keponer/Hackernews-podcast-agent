import requests
from bs4 import BeautifulSoup

from src.tools.scraper.clients.client import ScraperClient
from src.tools.scraper.models import ArticleContent
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ScraperRealClient(ScraperClient):
    """Implementation for scraping web pages via requests and BeautifulSoup."""

    def scrape(self, url: str) -> ArticleContent:
        if url.lower().endswith(".pdf"):
            return ArticleContent(url=url, error="URL points to a PDF file")

        try:
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/91.0.4472.124 Safari/537.36"
                )
            }
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()

            # Check for non-HTML content types
            content_type = response.headers.get("Content-Type", "").lower()
            if "application/pdf" in content_type:
                return ArticleContent(url=url, error="URL points to a PDF file")
            if (
                "text/html" not in content_type
                and "application/xhtml+xml" not in content_type
            ):
                logger.error(
                    "Scraping %s failed: Unsupported Content-Type: %s",
                    url,
                    content_type,
                )
                return ArticleContent(
                    url=url, error=f"Unsupported Content-Type: {content_type}"
                )

        except requests.exceptions.Timeout:
            logger.error("Scraping %s failed: Timeout fetching URL", url)
            return ArticleContent(url=url, error="Timeout fetching URL")
        except requests.exceptions.RequestException as e:
            logger.error("Scraping %s failed to fetch URL: %s", url, e)
            return ArticleContent(url=url, error=f"Failed to fetch URL: {str(e)}")

        soup = BeautifulSoup(response.text, "html.parser")

        # Extract title
        title_tag = soup.find("title")
        title = title_tag.text.strip() if title_tag else ""

        # Try to find the main article container
        article_body = soup.find("article") or soup.find("main")

        paragraphs = article_body.find_all("p") if article_body else soup.find_all("p")

        text = "\n\n".join(p.text.strip() for p in paragraphs if p.text.strip())

        if not text:
            logger.error("Scrape %s failed: Could not extract article text", url)
            return ArticleContent(
                url=url, title=title, error="Could not extract article text"
            )

        return ArticleContent(
            url=url,
            title=title,
            text=text,
        )
