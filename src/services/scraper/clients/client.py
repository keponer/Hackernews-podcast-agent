from abc import ABC, abstractmethod

from src.services.scraper.models import ArticleContent


class ScraperClient(ABC):
    """Interface for web scraping operations."""

    @abstractmethod
    def scrape(self, url: str) -> ArticleContent:
        """Scrape the given URL and return the extracted content.

        Args:
            url: The URL of the article to scrape.

        Returns:
            An ArticleContent object containing the extracted data or error details.
        """
        ...


def get_client() -> ScraperClient:
    """Factory function to get the appropriate client based on the environment."""
    from src.config.settings import settings

    if settings.MOCK_SCRAPER_SERVICES:
        from src.services.scraper.clients.mock_client import ScraperMockClient

        return ScraperMockClient()

    from src.services.scraper.clients.reader_client import ScraperReaderClient

    return ScraperReaderClient()
