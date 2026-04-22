import asyncio
import datetime

from src.config.telegram_settings import telegram_settings
from src.services.audio_converter.models import CompressedAudio
from src.services.telegram.client import TelegramPublisher
from src.utils.logger import get_logger

logger = get_logger(__name__)


async def deliver_episodes(compressed_files: list[CompressedAudio]) -> None:
    """
    Delivers the generated podcast episodes to the configured Telegram channel.

    This step iterates through the compressed audio files and uploads each to Telegram
    if delivery is enabled in settings.
    """
    if not telegram_settings.ENABLE_TELEGRAM_DELIVERY:
        logger.info("Telegram delivery is disabled. Skipping delivery step.")
        return

    if (
        not telegram_settings.TELEGRAM_BOT_TOKEN
        or not telegram_settings.TELEGRAM_CHANNEL_ID
    ):
        logger.warning(
            "Telegram credentials missing despite delivery being enabled. Skipping."
        )
        return

    publisher = TelegramPublisher(
        token=telegram_settings.TELEGRAM_BOT_TOKEN,
        channel_id=telegram_settings.TELEGRAM_CHANNEL_ID,
    )

    logger.info("--- Starting Telegram Delivery Phase ---")

    # Calculate current week for the roundup title
    year, week, _ = datetime.datetime.now().isocalendar()

    for i, audio in enumerate(compressed_files):
        # Determine the title based on whether it's a roundup or individual story
        if audio.story_id is None:
            # It's a roundup
            title = f"Weekly Roundup - Week {week}"
        else:
            # It's an individual story episode
            title = audio.title

        logger.info("[%d/%d] Delivering: %s", i + 1, len(compressed_files), title)

        await publisher.publish_audio(
            audio_bytes=audio.audio_bytes,
            filename=audio.filename,
            title=title,
            performer="HN Weekly Podcast",
        )

        # 2-second sleep between uploads to avoid rate limits as requested
        if i < len(compressed_files) - 1:
            logger.debug("Sleeping 2 seconds before next upload...")
            await asyncio.sleep(2)

    logger.info("Telegram delivery phase completed.")
