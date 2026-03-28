"""Pipeline Step 2: Podcast Generation."""

from src.pipeline.models import GeneratedScripts, StoryContent
from src.tools.hackernews.models import Comment
from src.tools.scriptwriter.models import PodcastScript
from src.tools.scriptwriter.tools import generate_roundup_script, generate_story_script
from src.tools.summarizer.models import ArticleSummary, CommentsSummary
from src.tools.summarizer.tools import summarize_article, summarize_comments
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


def generate_podcasts(content_data: list[StoryContent]) -> GeneratedScripts:
    """Phase 2: Summarize content and generate scripts via local LLM.

    Args:
        content_data: List of StoryContent payloads from Phase 1.

    Returns:
        GeneratedScripts containing the single roundup and list of story scripts.
    """
    logger.info("Phase 2: Generating Podcast Scripts for %d stories", len(content_data))

    story_scripts: list[PodcastScript] = []

    for item in content_data:
        logger.info("Generating scripts for story ID %d", item.story.id)

        # 1. Summarize Article
        article_summary = None
        if item.article and item.article.text:
            try:
                article_summary = summarize_article.invoke(
                    {"title": item.story.title, "text": item.article.text}
                )
            except Exception as e:
                logger.error("Failed to summarize article %d: %s", item.story.id, e)
        else:
            logger.info("Skipping article summary for %d (no text)", item.story.id)
            article_summary = ArticleSummary(
                title=item.story.title,
                hook="No article available.",
                key_points=["The linked article could not be retrieved."],
                summary="No content was available to synthesize.",
            )

        # 2. Summarize Comments
        comments_summary = None
        comments_text = _format_comments_text(item.comments)
        if comments_text.strip():
            try:
                comments_summary = summarize_comments.invoke(
                    {"story_id": item.story.id, "comments_text": comments_text}
                )
            except Exception as e:
                logger.error(
                    "Failed to summarize comments for %d: %s", item.story.id, e
                )
        else:
            logger.info("Skipping comments summary for %d (no comments)", item.story.id)
            comments_summary = CommentsSummary(
                story_id=item.story.id,
                total_comments_analyzed=0,
                key_insights=["No comments were available for this story."],
                notable_perspectives=[],
                summary="The community has not discussed this item yet.",
            )

        # 3. Generate Single-story Podcast Script
        if article_summary and comments_summary:
            try:
                script = generate_story_script.invoke(
                    {
                        "story_id": item.story.id,
                        "article_summary": article_summary,
                        "comments_summary": comments_summary,
                    }
                )
                story_scripts.append(script)
            except Exception as e:
                logger.error("Failed to generate script for %d: %s", item.story.id, e)

    # 4. Generate Roundup Script from compiled story scripts
    logger.info(
        "Generating weekly roundup script from %d story scripts", len(story_scripts)
    )
    roundup = None
    if story_scripts:
        try:
            roundup = generate_roundup_script.invoke({"story_scripts": story_scripts})
        except Exception as e:
            logger.error("Failed to generate roundup script: %s", e)
            raise RuntimeError(
                f"Roundup script generation failed permanently: {e}"
            ) from e
    else:
        raise RuntimeError("No valid story scripts were generated. Halting pipeline.")

    logger.info("Phase 2 complete! Prepared %d story scripts.", len(story_scripts))
    return GeneratedScripts(story_scripts=story_scripts, roundup_script=roundup)
