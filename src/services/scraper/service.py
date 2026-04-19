from src.services.scraper.clients.client import get_client
from src.services.scraper.models import ArticleContent
from src.utils.logger import get_logger

logger = get_logger(__name__)


def scrape_article(url: str) -> ArticleContent:
    """Scrapes the given URL and returns the extracted article content.

    Args:
        url: The URL of the article to scrape.

    Returns:
        ArticleContent object containing the scraped data or an error
        string if extraction failed.
    """
    logger.info("Scraping article content from URL: %s", url)
    client = get_client()
    return client.scrape(url)
