from telegram import Bot
from telegram.constants import ParseMode
from telegram.error import TelegramError

from src.utils.logger import get_logger

logger = get_logger(__name__)


class TelegramPublisher:
    """Service to publish audio files to a Telegram channel."""

    def __init__(self, token: str, channel_id: str):
        """Initialize the publisher with bot token and channel ID."""
        self.token = token
        self.channel_id = channel_id
        # We only initialize the Bot if token is present to avoid InvalidToken error
        self._bot: Bot | None = None

    @property
    def bot(self) -> Bot:
        """Lazily initialize the Telegram Bot."""
        if self._bot is None:
            if not self.token:
                raise ValueError("Telegram Bot token is missing.")
            self._bot = Bot(token=self.token)
        return self._bot

    async def publish_audio(
        self,
        audio_bytes: bytes,
        filename: str,
        title: str,
        performer: str = "HN Weekly Podcast",
        caption: str | None = None,
    ) -> str | None:
        """
        Publish an audio file to the configured Telegram channel.

        Returns:
            The file_id of the uploaded audio if successful, None otherwise.
        """
        if not self.token or not self.channel_id:
            logger.warning("Telegram credentials missing. Skipping upload.")
            return None

        try:
            logger.info(
                "Uploading '%s' to Telegram channel %s...", title, self.channel_id
            )

            # We use send_audio for native player support
            message = await self.bot.send_audio(
                chat_id=self.channel_id,
                audio=audio_bytes,
                title=title,
                performer=performer,
                caption=caption,
                parse_mode=ParseMode.HTML if caption else None,
                filename=filename,
            )

            if not message.audio:
                logger.error("Telegram API returned a message without audio.")
                raise ValueError("Telegram API returned a message without audio.")

            file_id = message.audio.file_id
            logger.info("Successfully published '%s'. File ID: %s", title, file_id)
            return file_id

        except TelegramError as e:
            logger.error("Failed to publish audio to Telegram: %s", e)
            raise
        except Exception as e:
            logger.error("Unexpected error during Telegram publication: %s", e)
            raise
