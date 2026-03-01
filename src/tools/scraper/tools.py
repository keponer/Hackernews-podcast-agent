from langchain_core.tools import tool

from src.tools.scraper.clients.client import get_client
from src.tools.scraper.models import ArticleContent


@tool
def scrape_article(url: str) -> ArticleContent:
    """Scrapes the given URL and returns the extracted article content.

    Args:
        url: The URL of the article to scrape.

    Returns:
        ArticleContent object containing the scraped data or an error
        string if extraction failed.
    """
    client = get_client()
    return client.scrape(url)
