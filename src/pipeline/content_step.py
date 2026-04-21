"""Pipeline Step 1: Content Collection."""

from src.pipeline.models import StoryContent
from src.services.hackernews import fetch_comments, fetch_weekly_stories
from src.services.scraper import scrape_article
from src.utils.logger import get_logger

logger = get_logger(__name__)


def collect_content(story_count: int = 10) -> list[StoryContent]:
    """Phase 1: Fetch top stories, scrape their articles, and fetch comments.

    Gracefully handles individual failures, skipping unreadable or fully
    broken stories, to ensure the pipeline continues deterministically.

    Args:
        story_count: Number of stories to collect.

    Returns:
        List of populated StoryContent objects.
    """
    logger.info("Phase 1: Collecting Content for %d stories", story_count)

    try:
        weekly_top_stories = fetch_weekly_stories(count=story_count)
    except Exception as e:
        logger.error("Failed to fetch weekly top stories: %s", e)
        return []

    processed_stories: list[StoryContent] = []

    for story in weekly_top_stories:
        logger.info("--- Processing Story: [%d] %s ---", story.id, story.title)

        article = None
        if story.url:
            try:
                logger.info("Scraping article for story %d: %s", story.id, story.url)
                article = scrape_article(url=story.url)
                if article:
                    logger.info(
                        "Scraped %d characters from article %d",
                        len(article.text),
                        story.id,
                    )
            except Exception as e:
                logger.error(
                    "Failed to scrape article for story %d (%s): %s",
                    story.id,
                    story.url,
                    e,
                )

        comments = []
        try:
            logger.info("Fetching comments for story %d", story.id)
            comments = fetch_comments(story_id=story.id, max_depth=3)
            logger.info("Fetched %d comments for story %d", len(comments), story.id)
        except Exception as e:
            logger.error("Failed to fetch comments for story %d: %s", story.id, e)

        processed_stories.append(
            StoryContent(
                story=story,
                article=article,
                comments=comments,
            )
        )

    logger.info(
        "Phase 1 complete: Collected data for %d stories.", len(processed_stories)
    )
    return processed_stories
