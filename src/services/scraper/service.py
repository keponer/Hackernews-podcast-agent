import hashlib

from src.services.scraper.clients.client import get_client
from src.services.scraper.models import ArticleContent
from src.utils.cache import cache
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _get_scrape_cache_key(url: str) -> str:
    """Generate cache key for scraped article based on URL hash."""
    url_hash = hashlib.sha256(url.encode("utf-8")).hexdigest()
    return f"scrape:article:{url_hash}"


def scrape_article(url: str) -> ArticleContent:
    """Scrapes the given URL and returns the extracted article content.

    Checks the local cache first by URL hash. On a miss, scrapes via the
    configured client and stores the result in cache with a 7-day TTL.

    Args:
        url: The URL of the article to scrape.

    Returns:
        ArticleContent object containing the scraped data or an error
        string if extraction failed.
    """
    cache_key = _get_scrape_cache_key(url)
    cached = cache.get_json(cache_key)
    if cached:
        logger.info("Scraper cache hit for URL: %s", url)
        return ArticleContent.model_validate(cached)

    logger.info("Scraping article content from URL: %s", url)
    client = get_client()
    result = client.scrape(url)

    # Cache with 7-day TTL (7 * 24 * 3600 = 604800 seconds)
    cache.set_json(cache_key, result.model_dump(mode="json"), ttl_seconds=7 * 24 * 3600)
    return result



