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
            f"Number of top stories to process (default: {settings.TOP_STORIES_COUNT})"
        ),
    )
    # TTY auto-detection for default dashboard setting
    default_dashboard = sys.stdout.isatty()
    parser.add_argument(
        "--dashboard",
        action="store_true",
        default=default_dashboard,
        help=(
            "Enable the Rich console progress dashboard "
            "(default: True if run in a TTY)"
        ),
    )
    parser.add_argument(
        "--no-dashboard",
        action="store_false",
        dest="dashboard",
        help="Disable the Rich console progress dashboard and show standard logs",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        default=False,
        help="Resume the latest interrupted pipeline run for the current week",
    )

    args = parser.parse_args()
    story_count = args.stories
    use_dashboard = args.dashboard
    resume = args.resume

    logger.info("Starting HackerNews Podcast Agent CLI")
    if resume:
        logger.info("Resuming weekly pipeline run")
    else:
        logger.info("Starting pipeline to process top %d stories", story_count)

    try:
        audio_files = await run_weekly_pipeline(
            story_count=story_count, use_dashboard=use_dashboard, resume=resume
        )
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
