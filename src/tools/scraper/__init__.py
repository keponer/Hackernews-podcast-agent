"""Web scraper tool package."""

# Models
from .models import ArticleContent

# Tools
from .tools import scrape_article

__all__ = [
    # Models
    "ArticleContent",
    # Tools
    "scrape_article",
]
