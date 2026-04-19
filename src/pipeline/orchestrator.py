from pathlib import Path

from src.config.settings import settings
from src.pipeline.audio_step import generate_audio
from src.pipeline.content_step import collect_content
from src.pipeline.podcast_step import generate_podcasts
from src.services.tts.models import AudioFile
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

        if audio_files:
            logger.info("Saving generated audio files to %s", settings.OUTPUT_DIR)
            output_dir = Path(settings.OUTPUT_DIR)
            output_dir.mkdir(parents=True, exist_ok=True)
            for audio in audio_files:
                file_path = output_dir / audio.filename
                with file_path.open("wb") as f:
                    f.write(audio.audio_bytes)
                logger.debug("Saved %s", file_path)

        logger.info(
            "Pipeline complete! Successfully generated and saved %d podcast episodes.",
            len(audio_files),
        )
        return audio_files

    except Exception as e:
        logger.error("Catastrophic error during pipeline execution: %s", e)
        raise
