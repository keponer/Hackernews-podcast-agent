from typing import Any

from src.pipeline.models import GeneratedScripts, StoryContent
from src.services.hackernews.models import Comment
from src.services.scriptwriter import generate_roundup_script, generate_story_script
from src.services.scriptwriter.models import PodcastScript
from src.services.summarizer import summarize_article, summarize_comments
from src.services.summarizer.models import ArticleSummary, CommentsSummary
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _format_comments_text(comments: list[Comment]) -> str:
    """Recursively formats a list of comments into a single text block."""
    text_blocks = []

    def _recurse(node: Comment, depth: int = 0) -> None:
        if node.text:
            indent = "  " * depth
            author = node.author or "Anonymous"
            text_blocks.append(f"{indent}[{author}]: {node.text}")
        for child in node.children:
            _recurse(child, depth + 1)

    for c in comments:
        _recurse(c)

    return "\n".join(text_blocks)


def generate_podcasts(
    content_data: list[StoryContent], tracker: Any = None
) -> GeneratedScripts:
    """Phase 2: Summarize content and generate scripts via local LLM.

    Args:
        content_data: List of StoryContent payloads from Phase 1.
        tracker: Optional progress tracker dashboard.

    Returns:
        GeneratedScripts containing the single roundup and list of story scripts.
    """
    logger.info("Phase 2: Generating Podcast Scripts for %d stories", len(content_data))

    story_scripts: list[PodcastScript] = []
    story_summaries: dict[int, str] = {}

    for item in content_data:
        logger.info(
            "--- Generating Script: [%d] %s ---", item.story.id, item.story.title
        )
        if tracker:
            tracker.update_status(item.story.id, "summary", "Summarizing")

        # 1. Summarize Article
        article_summary = None
        if item.article and item.article.text:
            try:
                logger.info(
                    "Summarizing article for story %d (length: %d)",
                    item.story.id,
                    len(item.article.text),
                )
                article_summary = summarize_article(
                    title=item.story.title,
                    text=item.article.text,
                    story_id=item.story.id,
                    tracker=tracker,
                )
                logger.info(
                    "Successfully summarized article %d: Hook: '%s' (%d key points)",
                    item.story.id,
                    article_summary.hook,
                    len(article_summary.key_points),
                )
            except Exception as e:
                logger.error(
                    "Failed to summarize article for story %d: %s", item.story.id, e
                )
        else:
            logger.info(
                "Skipping article summary for story %d (no content available)",
                item.story.id,
            )
            article_summary = ArticleSummary(
                title=item.story.title,
                hook="No article available.",
                key_points=["The linked article could not be retrieved."],
                summary="No content was available to synthesize.",
            )

        if article_summary:
            story_summaries[item.story.id] = article_summary.hook

        # 2. Summarize Comments
        comments_summary = None
        comments_text = _format_comments_text(item.comments)
        if comments_text.strip():
            try:
                logger.info(
                    "Summarizing comments for story %d (length: %d)",
                    item.story.id,
                    len(comments_text),
                )
                comments_summary = summarize_comments(
                    story_id=item.story.id,
                    comments_text=comments_text,
                    tracker=tracker,
                )
                logger.info(
                    "Successfully summarized comments for story %d: "
                    "analyzed %d comments, %d insights, %d perspectives",
                    item.story.id,
                    comments_summary.total_comments_analyzed,
                    len(comments_summary.key_insights),
                    len(comments_summary.notable_perspectives),
                )
            except Exception as e:
                logger.error(
                    "Failed to summarize comments for story %d: %s", item.story.id, e
                )
        else:
            logger.info(
                "Skipping comments summary for story %d (no comments found)",
                item.story.id,
            )
            comments_summary = CommentsSummary(
                story_id=item.story.id,
                total_comments_analyzed=0,
                key_insights=["No comments were available for this story."],
                notable_perspectives=[],
                summary="The community has not discussed this item yet.",
            )

        if tracker:
            tracker.update_status(item.story.id, "summary", "✅ Done")

        # 3. Generate Single-story Podcast Script
        if article_summary and comments_summary:
            try:
                if tracker:
                    tracker.update_status(item.story.id, "script", "Generating")
                logger.info("Generating podcast script for story %d", item.story.id)
                script = generate_story_script(
                    story_id=item.story.id,
                    article_summary=article_summary,
                    comments_summary=comments_summary,
                    tracker=tracker,
                )
                story_scripts.append(script)
                total_words = sum(len(turn.text.split()) for turn in script.dialogue)
                logger.info(
                    "Successfully generated script for story %d: "
                    "%d dialogue turns, ~%d words",
                    item.story.id,
                    len(script.dialogue),
                    total_words,
                )
                if tracker:
                    tracker.update_status(
                        item.story.id, "script", f"✅ {total_words} words"
                    )
            except Exception as e:
                logger.error(
                    "Failed to generate podcast script for story %d: %s",
                    item.story.id,
                    e,
                )
                if tracker:
                    tracker.update_status(item.story.id, "script", "❌ Failed")
        else:
            if tracker:
                tracker.update_status(item.story.id, "script", "❌ Missing Summary")

    # 4. Generate Roundup Script from compiled story scripts
    logger.info(
        "Generating weekly roundup script from %d story scripts", len(story_scripts)
    )
    if tracker:
        tracker.update_roundup_status("script", "Generating")
    roundup = None
    if story_scripts:
        try:
            roundup = generate_roundup_script(
                story_scripts=story_scripts, tracker=tracker
            )
            total_words = sum(len(turn.text.split()) for turn in roundup.dialogue)
            logger.info(
                "Successfully generated weekly roundup script: "
                "%d dialogue turns, ~%d words",
                len(roundup.dialogue),
                total_words,
            )
            if tracker:
                tracker.update_roundup_status("script", f"✅ {total_words} words")
        except Exception as e:
            logger.error("Failed to generate roundup script: %s", e)
            if tracker:
                tracker.update_roundup_status("script", "❌ Failed")
            raise RuntimeError(
                f"Roundup script generation failed permanently: {e}"
            ) from e
    else:
        if tracker:
            tracker.update_roundup_status("script", "❌ Failed")
        raise RuntimeError("No valid story scripts were generated. Halting pipeline.")

    logger.info("Phase 2 complete! Prepared %d story scripts.", len(story_scripts))
    return GeneratedScripts(
        story_scripts=story_scripts,
        roundup_script=roundup,
        story_summaries=story_summaries,
    )
