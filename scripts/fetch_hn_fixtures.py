"""Utility script to fetch the current Top 10 HN stories and save them as .md fixtures.

This script uses the existing project services (HackerNews, Scraper) to
retrieve real data and format it into markdown files for functional testing.
"""

import re
import sys
from pathlib import Path

# Add the project root to sys.path so we can import src
project_root = Path(__file__).parent.parent.resolve()
sys.path.append(str(project_root))

from src.services.hackernews import fetch_comments, fetch_top_stories  # noqa: E402
from src.services.hackernews.models import Comment  # noqa: E402
from src.services.scraper import scrape_article  # noqa: E402
from src.utils.logger import get_logger  # noqa: E402

logger = get_logger(__name__)

FIXTURE_DIR = Path("tests/resources/hn_fixtures")


def _format_comments_text(comments: list[Comment]) -> str:
    """Recursively formats a list of comments into a single text block."""
    text_blocks = []

    def _recurse(node: Comment, depth: int = 0) -> None:
        if node.text:
            indent = "  " * depth
            author = node.author or "Anonymous"
            # Clean up some common HTML tags from HN comments for better MD readability
            text = node.text
            text = text.replace("<p>", "\n\n").replace("</p>", "")
            text = text.replace("<i>", "*").replace("</i>", "*")
            text = re.sub(r'<a href="(.*?)".*?>(.*?)</a>', r"[\2](\1)", text)

            text_blocks.append(f"{indent}[{author}]: {text}")
        for child in node.children:
            _recurse(child, depth + 1)

    for c in comments:
        _recurse(c)

    return "\n".join(text_blocks)


def main() -> None:
    """Main execution block."""
    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)

    logger.info("Fetching top 10 stories...")
    try:
        stories = fetch_top_stories(count=10)
    except Exception as e:
        logger.error("Failed to fetch stories: %s", e)
        return

    for i, story in enumerate(stories, 1):
        slug = re.sub(r"[^a-z0-9]+", "-", story.title.lower()).strip("-")[:50]
        filename = f"story_{i:03d}_{slug}.md"
        filepath = FIXTURE_DIR / filename

        logger.info("Processing [%d/%d]: %s", i, len(stories), story.title)

        # 1. Scrape Article
        article_text = "No article content available."
        if story.url:
            try:
                article = scrape_article(story.url)
                if article and article.text:
                    article_text = article.text
            except Exception as e:
                logger.warning("Failed to scrape article %s: %s", story.url, e)

        # 2. Fetch Comments
        comments_text = "No comments available."
        try:
            comments = fetch_comments(story.id, max_depth=3)
            if comments:
                comments_text = _format_comments_text(comments)
        except Exception as e:
            logger.warning("Failed to fetch comments for story %d: %s", story.id, e)

        # 3. Write Markdown
        md_content = f"""---
id: {story.id}
title: {story.title}
url: {story.url or "N/A"}
score: {story.score or 0}
author: {story.author or "N/A"}
---

# Article Content

{article_text}

# Comments

{comments_text}
"""
        with filepath.open("w", encoding="utf-8") as f:
            f.write(md_content)

        logger.info("Saved fixture: %s", filepath)


if __name__ == "__main__":
    main()
