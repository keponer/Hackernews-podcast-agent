import datetime
from pathlib import Path

from src.config.settings import settings
from src.pipeline.audio_step import generate_audio
from src.pipeline.compression_step import compress_audio_files
from src.pipeline.content_step import collect_content
from src.pipeline.delivery_step import deliver_episodes
from src.pipeline.podcast_step import generate_podcasts
from src.services.audio_converter.models import CompressedAudio
from src.utils.logger import get_logger

logger = get_logger(__name__)


async def run_weekly_pipeline(story_count: int = 10) -> list[CompressedAudio]:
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

        # Phase 4: Compressing Audio
        logger.info("--- Phase 4: Compressing Audio ---")
        compressed_files = compress_audio_files(audio_files)

        if compressed_files:
            # Determine versioned output directory: podcast_(week)_(year)_(iteration)
            year, week, _ = datetime.datetime.now().isocalendar()
            base_dir = Path(settings.OUTPUT_DIR)

            iteration = 0
            while True:
                episode_dir_name = f"podcast_{week}_{year}_{iteration}"
                episode_dir = base_dir / episode_dir_name
                if not episode_dir.exists():
                    break
                iteration += 1

            episode_dir.mkdir(parents=True, exist_ok=True)

            logger.info(
                "Phase 4 complete. Successfully compressed %d audio files. "
                "Saving to %s",
                len(compressed_files),
                episode_dir,
            )

            for audio in compressed_files:
                file_path = episode_dir / audio.filename
                with file_path.open("wb") as f:
                    f.write(audio.audio_bytes)
                logger.info(
                    "Saved compressed audio: %s (%.2f MB)",
                    file_path,
                    len(audio.audio_bytes) / 1024 / 1024,
                )

            # Phase 5: Telegram Delivery
            logger.info("--- Phase 5: Telegram Delivery ---")
            await deliver_episodes(compressed_files)

        logger.info(
            "Pipeline successfully finished! Total episodes generated: %d",
            len(compressed_files),
        )
        return compressed_files

    except Exception as e:
        logger.error(
            "Catastrophic error in run_weekly_pipeline (story_count=%d): %s",
            story_count,
            e,
            exc_info=True,
        )
        raise
