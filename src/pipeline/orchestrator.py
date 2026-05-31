import datetime
from pathlib import Path

from src.config.settings import settings
from src.pipeline.audio_step import generate_audio
from src.pipeline.compression_step import compress_audio_files
from src.pipeline.content_step import collect_content
from src.pipeline.delivery_step import deliver_episodes
from src.pipeline.podcast_step import generate_podcasts
from src.services.tts.models import AudioFile
from src.utils.logger import get_logger

from src.utils.cache import cache

logger = get_logger(__name__)


def _resolve_session(
    resume: bool, story_count: int
) -> tuple[str, list[int] | None, Path]:
    """Resolve the session ID, story IDs to process, and output directory."""
    year, week, _ = datetime.datetime.now().isocalendar()
    base_dir = Path(settings.OUTPUT_DIR)

    session_id = None
    story_ids = None

    if resume:
        latest_session = cache.get_latest_session(week, year)
        if latest_session:
            session_id = latest_session["session_id"]
            story_ids = latest_session["story_ids"]
            logger.info("Resuming pipeline run for session: %s", session_id)
        else:
            logger.info(
                "No existing session found to resume for week %d, year %d. "
                "Starting a new session.",
                week,
                year,
            )

    if session_id is None:
        # Determine next iteration index
        iteration = 0
        while True:
            session_id = f"podcast_{week}_{year}_{iteration}"
            episode_dir = base_dir / session_id
            if not episode_dir.exists() and not cache.session_exists(session_id):
                break
            iteration += 1
        logger.info("Starting new pipeline session: %s", session_id)

    episode_dir = base_dir / session_id
    episode_dir.mkdir(parents=True, exist_ok=True)
    return session_id, story_ids, episode_dir


async def run_weekly_pipeline(
    story_count: int = 10, use_dashboard: bool = False, resume: bool = False
) -> list[AudioFile]:
    """Executes the deterministic weekly podcast generation pipeline."""
    from src.utils.logger import configure_file_logging

    configure_file_logging()

    tracker = None
    if use_dashboard:
        from src.pipeline.tracker import PipelineTracker
        from src.utils.logger import configure_tracker_logging

        tracker = PipelineTracker(story_count)
        configure_tracker_logging(tracker)
        tracker.start()

    logger.info("Starting HackerNews Pipeline for %d stories...", story_count)

    session_id, story_ids, episode_dir = _resolve_session(resume, story_count)
    year, week, _ = datetime.datetime.now().isocalendar()


    try:
        # Phase 1: Collecting Content
        logger.info("--- Phase 1: Collecting Content ---")
        content_data = collect_content(
            story_count=story_count, story_ids=story_ids, tracker=tracker
        )
        if not content_data:
            logger.error("No content collected. Halting pipeline.")
            return []

        # If this is a new run, initialize the session with the fetched story IDs
        if story_ids is None:
            story_ids = [item.story.id for item in content_data]
            cache.set_session(
                session_id=session_id,
                week=week,
                year=year,
                story_ids=story_ids,
                status="started",
            )

        # Phase 2: Generating Podcast Scripts
        logger.info("--- Phase 2: Generating Podcast Scripts ---")
        podcast_scripts = generate_podcasts(content_data, tracker=tracker)

        # Phase 3: Synthesizing Audio
        logger.info("--- Phase 3: Synthesizing Audio ---")
        audio_files = generate_audio(podcast_scripts, tracker=tracker)

        if audio_files:
            logger.info(
                "Phase 3 complete. Saving %d raw audio files to %s",
                len(audio_files),
                episode_dir,
            )

            for audio in audio_files:
                file_path = episode_dir / audio.filename
                with file_path.open("wb") as f:
                    f.write(audio.audio_bytes)
                logger.info(
                    "Saved raw audio: %s (%.2f MB)",
                    file_path,
                    len(audio.audio_bytes) / 1024 / 1024,
                )

            # Phase 4: Compressing Audio (For delivery only)
            logger.info("--- Phase 4: Compressing Audio for Delivery ---")
            compressed_files = compress_audio_files(audio_files, tracker=tracker)

            if compressed_files:
                # Phase 5: Telegram Delivery
                logger.info("--- Phase 5: Telegram Delivery ---")
                await deliver_episodes(
                    compressed_files=compressed_files,
                    content_data=content_data,
                    story_summaries=podcast_scripts.story_summaries,
                    tracker=tracker,
                    session_id=session_id,
                )
            else:
                logger.warning("No compressed files generated. Skipping delivery.")

        # Update session status to completed
        cache.set_session_status(session_id, "completed")

        logger.info(
            "Pipeline successfully finished! Total episodes generated: %d",
            len(audio_files),
        )
        return audio_files

    except Exception as e:
        logger.error(
            "Catastrophic error in run_weekly_pipeline (story_count=%d): %s",
            story_count,
            e,
            exc_info=True,
        )
        raise
    finally:
        if tracker:
            tracker.stop()

