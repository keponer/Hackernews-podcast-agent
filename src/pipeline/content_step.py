from typing import Any

from src.pipeline.models import StoryContent
from src.services.hackernews import fetch_comments, fetch_weekly_stories, fetch_story
from src.services.scraper import scrape_article
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _get_target_stories(story_count: int, story_ids: list[int] | None) -> list[Any]:
    """Retrieve target stories from HN, either from a specific ID list or by top weekly stories."""
    if story_ids is not None:
        logger.info("Phase 1: Collecting Content for %d specific stories (resume)", len(story_ids))
        weekly_top_stories = []
        for sid in story_ids:
            try:
                story = fetch_story(sid)
                if story:
                    weekly_top_stories.append(story)
            except Exception as e:
                logger.error("Failed to fetch story details for ID %d: %s", sid, e)
        return weekly_top_stories
    else:
        logger.info("Phase 1: Collecting Content for top %d stories", story_count)
        try:
            return fetch_weekly_stories(count=story_count)
        except Exception as e:
            logger.error("Failed to fetch weekly top stories: %s", e)
            return []


def collect_content(
    story_count: int = 10,
    story_ids: list[int] | None = None,
    tracker: Any = None,
) -> list[StoryContent]:
    """Phase 1: Fetch top stories, scrape their articles, and fetch comments.

    Gracefully handles individual failures, skipping unreadable or fully
    broken stories, to ensure the pipeline continues deterministically.

    Args:
        story_count: Number of stories to collect (only used if story_ids is None).
        story_ids: Optional list of story IDs to retrieve specifically (for resume).
        tracker: Optional progress tracker dashboard.

    Returns:
        List of populated StoryContent objects.
    """
    weekly_top_stories = _get_target_stories(story_count, story_ids)
    if not weekly_top_stories:
        return []


    if tracker:
        tracker.set_stories(weekly_top_stories)


    processed_stories: list[StoryContent] = []

    for story in weekly_top_stories:
        logger.info("--- Processing Story: [%d] %s ---", story.id, story.title)

        article = None
        if story.url:
            try:
                if tracker:
                    tracker.update_status(story.id, "scrape", "Scraping")
                logger.info("Scraping article for story %d: %s", story.id, story.url)
                article = scrape_article(url=story.url)
                if article:
                    logger.info(
                        "Scraped %d characters from article %d",
                        len(article.text),
                        story.id,
                    )
                    if tracker:
                        char_count = f"{len(article.text) / 1024:.1f}k chars"
                        tracker.update_status(story.id, "scrape", f"✅ {char_count}")
                else:
                    if tracker:
                        tracker.update_status(story.id, "scrape", "❌ Empty")
            except Exception as e:
                logger.error(
                    "Failed to scrape article for story %d (%s): %s",
                    story.id,
                    story.url,
                    e,
                )
                if tracker:
                    tracker.update_status(story.id, "scrape", "❌ Failed")
        else:
            logger.info("Skipping scraping for story %d: no URL present", story.id)
            if tracker:
                tracker.update_status(story.id, "scrape", "➖ No URL")

        comments = []
        try:
            if tracker:
                tracker.update_status(story.id, "comments", "Fetching")
            logger.info("Fetching comments for story %d", story.id)
            comments = fetch_comments(story_id=story.id, max_depth=3)
            logger.info("Fetched %d comments for story %d", len(comments), story.id)
            if tracker:
                tracker.update_status(story.id, "comments", f"✅ {len(comments)}")
        except Exception as e:
            logger.error("Failed to fetch comments for story %d: %s", story.id, e)
            if tracker:
                tracker.update_status(story.id, "comments", "❌ Failed")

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
