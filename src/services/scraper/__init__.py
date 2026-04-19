"""Web scraper service package."""

# Models
from .models import ArticleContent

# Service
from .service import scrape_article

__all__ = [
    # Models
    "ArticleContent",
    # Service
    "scrape_article",
]
