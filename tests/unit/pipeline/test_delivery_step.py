from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.pipeline.delivery_step import deliver_episodes
from src.services.audio_converter.models import CompressedAudio


@pytest.mark.asyncio
async def test_deliver_episodes_disabled() -> None:
    """Test that delivery is skipped when disabled in settings."""
    with patch("src.pipeline.delivery_step.telegram_settings") as mock_settings:
        mock_settings.ENABLE_TELEGRAM_DELIVERY = False

        with patch(
            "src.pipeline.delivery_step.TelegramPublisher"
        ) as mock_publisher_cls:
            await deliver_episodes([])

            mock_publisher_cls.assert_not_called()


@pytest.mark.asyncio
async def test_deliver_episodes_success() -> None:
    """Test successful delivery of multiple files with correct titles and sleep."""
    with patch("src.pipeline.delivery_step.telegram_settings") as mock_settings:
        mock_settings.ENABLE_TELEGRAM_DELIVERY = True
        mock_settings.TELEGRAM_BOT_TOKEN = "token"
        mock_settings.TELEGRAM_CHANNEL_ID = "@channel"

        mock_publisher = MagicMock()
        mock_publisher.publish_audio = AsyncMock()

        # Test data: one roundup (story_id=None) and one story episode
        files = [
            CompressedAudio(
                story_id=None,
                title="Roundup",
                audio_bytes=b"bytes1",
                filename="roundup.mp3",
                bitrate="192k",
            ),
            CompressedAudio(
                story_id=123,
                title="Story 123",
                audio_bytes=b"bytes2",
                filename="story.mp3",
                bitrate="192k",
            ),
        ]

        with (
            patch(
                "src.pipeline.delivery_step.TelegramPublisher",
                return_value=mock_publisher,
            ),
            patch(
                "src.pipeline.delivery_step.asyncio.sleep", AsyncMock()
            ) as mock_sleep,
        ):
            await deliver_episodes(files)

            assert mock_publisher.publish_audio.call_count == 2

            # Check roundup title
            roundup_call = mock_publisher.publish_audio.call_args_list[0]
            assert "Weekly Roundup - Week" in roundup_call.kwargs["title"]

            # Check story title
            story_call = mock_publisher.publish_audio.call_args_list[1]
            assert story_call.kwargs["title"] == "Story 123"

            # Check sleep was called once (between 2 files)
            mock_sleep.assert_called_once_with(2)
