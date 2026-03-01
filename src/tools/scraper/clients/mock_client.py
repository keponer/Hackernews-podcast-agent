from src.tools.scraper.clients.client import ScraperClient
from src.tools.scraper.models import ArticleContent


class ScraperMockClient(ScraperClient):
    """Implementation that returns mock article content for testing."""

    def scrape(self, url: str) -> ArticleContent:
        if "paywall" in url:
            return ArticleContent(url=url, error="Paywall detected")
        if "pdf" in url:
            return ArticleContent(url=url, error="URL points to a PDF file")
        if "error" in url:
            return ArticleContent(url=url, error="Failed to fetch URL")

        return ArticleContent(
            url=url,
            title="Mock Article Title",
            text=(
                "This is a mock article body used for testing purposes. "
                "It contains enough text to simulate a real article extraction "
                "without hitting the network."
            ),
            author="Mock Author",
            published_date="2024-01-01",
        )
