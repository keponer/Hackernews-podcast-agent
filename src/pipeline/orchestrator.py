from src.pipeline.audio_step import generate_audio
from src.pipeline.content_step import collect_content
from src.pipeline.podcast_step import generate_podcasts
from src.tools.tts.models import AudioFile
from src.utils.logger import get_logger

logger = get_logger(__name__)


def run_weekly_pipeline(story_count: int = 10) -> list[AudioFile]:
    """Executes the deterministic weekly podcast generation pipeline."""
    logger.info("Starting HackerNews Pipeline for %d stories...", story_count)

    try:
        # Phase 1: Collecting Content
        logger.info("--- Phase 1: Collecting Content ---")
        content_data = collect_content(story_count)
        if not content_data:
            logger.error("No content collected. Halting pipeline.")
            return []

        # Phase 2: Generating Podcast Scripts
        logger.info("--- Phase 2: Generating Podcast Scripts ---")
        podcast_scripts = generate_podcasts(content_data)

        # Phase 3: Synthesizing Audio
        logger.info("--- Phase 3: Synthesizing Audio ---")
        audio_files = generate_audio(podcast_scripts)

        logger.info(
            "Pipeline complete! Successfully generated %d podcast episodes.",
            len(audio_files),
        )
        return audio_files

    except Exception as e:
        logger.error("Catastrophic error during pipeline execution: %s", e)
        raise
