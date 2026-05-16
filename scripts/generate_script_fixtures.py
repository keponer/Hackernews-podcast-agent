"""Utility script to generate and save script fixtures for TTS functional testing.

This script loads the 10 summary fixtures, runs the real scriptwriter service,
and saves the PodcastScript objects as JSON files.
Requires a running local LLM.
"""

import json
import sys
from pathlib import Path

# Add the project root to sys.path
project_root = Path(__file__).parent.parent.resolve()
sys.path.append(str(project_root))

from src.services.scriptwriter.service import generate_story_script  # noqa: E402
from src.services.summarizer.models import ArticleSummary, CommentsSummary  # noqa: E402
from src.utils.logger import get_logger  # noqa: E402

logger = get_logger(__name__)

SUMMARY_FIXTURE_DIR = project_root / "tests" / "resources" / "summary_fixtures"
SCRIPT_FIXTURE_DIR = project_root / "tests" / "resources" / "script_fixtures"


def main() -> None:
    """Main execution block."""
    SCRIPT_FIXTURE_DIR.mkdir(parents=True, exist_ok=True)

    if not SUMMARY_FIXTURE_DIR.exists():
        logger.error("Summary fixtures directory not found at %s", SUMMARY_FIXTURE_DIR)
        return

    summary_files = sorted(
        [f for f in SUMMARY_FIXTURE_DIR.iterdir() if f.suffix == ".json"]
    )
    logger.info("Found %d summary fixtures to process.", len(summary_files))

    for summary_file in summary_files:
        logger.info("--- Processing: %s ---", summary_file.name)

        # Skip if already exists
        output_path = SCRIPT_FIXTURE_DIR / summary_file.name
        if output_path.exists():
            logger.info(
                "Script fixture already exists for %s. Skipping.", summary_file.name
            )
            continue

        with summary_file.open(encoding="utf-8") as f:
            data = json.load(f)

        story_id = data["story_id"]
        art_data = data.get("article_summary")
        com_data = data.get("comments_summary")

        if not art_data:
            logger.warning("Incomplete summary data for %d. Skipping.", story_id)
            continue

        # Parse into Pydantic models
        article_summary = ArticleSummary(**art_data)

        if com_data:
            comments_summary = CommentsSummary(**com_data)
        else:
            comments_summary = CommentsSummary(
                story_id=story_id,
                total_comments_analyzed=0,
                key_insights=[],
                notable_perspectives=[],
                summary="No comments available.",
            )

        try:
            logger.info("Generating podcast script for story %d", story_id)
            script_obj = generate_story_script(
                story_id=story_id,
                article_summary=article_summary,
                comments_summary=comments_summary,
            )

            # Save as JSON
            with output_path.open("w", encoding="utf-8") as f:
                json.dump(script_obj.model_dump(), f, indent=2)

            logger.info("Saved script fixture: %s", output_path)

        except Exception as e:
            logger.error("Failed to generate script for story %d: %s", story_id, e)


if __name__ == "__main__":
    main()
