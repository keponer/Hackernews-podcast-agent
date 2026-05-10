"""Utility script to generate and save summarizer outputs for scriptwriter testing.

This script loads the 10 HN fixtures, runs the real summarizer service,
and saves the ArticleSummary and CommentsSummary objects as JSON files.
Requires a running local LLM.
"""

import json
import re
import sys
from pathlib import Path

# Add the project root to sys.path
project_root = Path(__file__).parent.parent.resolve()
sys.path.append(str(project_root))

from src.services.summarizer.service import (  # noqa: E402
    summarize_article,
    summarize_comments,
)
from src.utils.logger import get_logger  # noqa: E402

logger = get_logger(__name__)

HN_FIXTURE_DIR = project_root / "tests" / "resources" / "hn_fixtures"
SUMMARY_FIXTURE_DIR = project_root / "tests" / "resources" / "summary_fixtures"


def main() -> None:
    """Main execution block."""
    SUMMARY_FIXTURE_DIR.mkdir(parents=True, exist_ok=True)

    if not HN_FIXTURE_DIR.exists():
        logger.error("HN fixtures directory not found at %s", HN_FIXTURE_DIR)
        return

    hn_files = sorted([f for f in HN_FIXTURE_DIR.iterdir() if f.suffix == ".md"])
    logger.info("Found %d HN fixtures to summarize.", len(hn_files))

    for hn_file in hn_files:
        logger.info("--- Processing: %s ---", hn_file.name)
        with hn_file.open(encoding="utf-8") as f:
            content = f.read()

        # Parse frontmatter and content
        fm_match = re.search(r"^---\n(.*?)\n---\n", content, re.DOTALL)
        if not fm_match:
            logger.warning("No frontmatter found in %s. Skipping.", hn_file.name)
            continue

        fm_text = fm_match.group(1)
        fm_data = {}
        for line in fm_text.split("\n"):
            if ":" in line:
                k, v = line.split(":", 1)
                fm_data[k.strip()] = v.strip()

        story_id = int(fm_data.get("id", 0))
        title = fm_data.get("title", "Unknown")

        # Article Content
        article_match = re.search(
            r"# Article Content\n\n(.*?)\n\n# Comments", content, re.DOTALL
        )
        article_text = article_match.group(1).strip() if article_match else ""

        # Comments
        comments_match = re.search(r"# Comments\n\n(.*)$", content, re.DOTALL)
        comments_text = comments_match.group(1).strip() if comments_match else ""

        # 1. Summarize Article
        article_summary = None
        if article_text and article_text != "No article content available.":
            try:
                logger.info("Summarizing article for story %d", story_id)
                art_summary_obj = summarize_article(title=title, text=article_text)
                article_summary = art_summary_obj.model_dump()
            except Exception as e:
                logger.error("Failed to summarize article %d: %s", story_id, e)

        # 2. Summarize Comments
        comments_summary = None
        if comments_text and comments_text != "No comments available.":
            try:
                logger.info("Summarizing comments for story %d", story_id)
                com_summary_obj = summarize_comments(
                    story_id=story_id, comments_text=comments_text
                )
                comments_summary = com_summary_obj.model_dump()
            except Exception as e:
                logger.error("Failed to summarize comments %d: %s", story_id, e)

        # 3. Save as JSON
        fixture_data = {
            "story_id": story_id,
            "title": title,
            "article_summary": article_summary,
            "comments_summary": comments_summary,
        }

        output_filename = hn_file.with_suffix(".json").name
        output_path = SUMMARY_FIXTURE_DIR / output_filename
        with output_path.open("w", encoding="utf-8") as f:
            json.dump(fixture_data, f, indent=2)

        logger.info("Saved summary fixture: %s", output_path)


if __name__ == "__main__":
    main()
