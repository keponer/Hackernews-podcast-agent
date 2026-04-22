import argparse
import asyncio
import sys

from src.config.settings import settings
from src.pipeline.orchestrator import run_weekly_pipeline
from src.utils.logger import get_logger

logger = get_logger(__name__)


async def main_async() -> int:
    """Async implementation of the CLI entry point."""
    parser = argparse.ArgumentParser(
        description="HackerNews Podcast Agent. Runs the podcast generation pipeline."
    )
    parser.add_argument(
        "--stories",
        type=int,
        default=settings.TOP_STORIES_COUNT,
        help=(
            f"Number of top stories to process "
            f"(default: {settings.TOP_STORIES_COUNT})"
        ),
    )

    args = parser.parse_args()
    story_count = args.stories

    logger.info("Starting HackerNews Podcast Agent CLI")
    logger.info("Starting pipeline to process top %d stories", story_count)

    try:
        audio_files = await run_weekly_pipeline(story_count=story_count)
        if audio_files:
            logger.info("Podcast generation successful! Generated files:")
            for audio in audio_files:
                logger.info("  - %s (Story ID: %s)", audio.filename, audio.story_id)
        else:
            logger.info("Pipeline executed, but no audio files were generated.")
        return 0
    except Exception as e:
        logger.error("Pipeline execution failed: %s", e)
        return 1


def main() -> int:
    """CLI entry point for the HackerNews Podcast Agent."""
    return asyncio.run(main_async())


if __name__ == "__main__":
    sys.exit(main())
