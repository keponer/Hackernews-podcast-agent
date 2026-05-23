"""Integration tests for the delivery step of the pipeline.

Verifies end-to-end integration between deliver_episodes and the real
TelegramPublisher/Telegram API.
"""

from pathlib import Path

import pytest

from src.config.telegram_settings import telegram_settings
from src.pipeline.delivery_step import deliver_episodes
from src.pipeline.models import StoryContent
from src.services.audio_converter.models import CompressedAudio
from src.services.hackernews.models import Story


@pytest.mark.integration
@pytest.mark.asyncio
async def test_deliver_episodes_telegram_integration() -> None:
    """Test that deliver_episodes successfully uploads audio files to Telegram."""
    if (
        not telegram_settings.TELEGRAM_BOT_TOKEN
        or not telegram_settings.TELEGRAM_CHANNEL_ID
    ):
        pytest.skip(
            "Test requires TELEGRAM_BOT_TOKEN and TELEGRAM_CHANNEL_ID to be set in env"
        )

    mp3_path = Path("tests/resources/podcast/roundup.mp3")
    if not mp3_path.exists():
        pytest.skip(f"Test requires {mp3_path} to exist.")

    audio_bytes = mp3_path.read_bytes()

    # Build realistic CompressedAudio instances using real mp3 bytes
    files = [
        CompressedAudio(
            story_id=None,
            title="Roundup Integration Test",
            audio_bytes=audio_bytes,
            filename="roundup_test.mp3",
            bitrate="192k",
        ),
        CompressedAudio(
            story_id=9999,
            title="Story Integration Test Title",
            audio_bytes=audio_bytes,
            filename="story_test.mp3",
            bitrate="192k",
        ),
    ]

    # Build realistic StoryContent instances
    content_data = [
        StoryContent(
            story=Story(
                id=9999,
                title="Integration Testing & Learning",
                url="https://example.com/integration-test",
                by="tester",
                type="story",
                score=42,
                descendants=7,
            )
        )
    ]

    story_summaries = {
        9999: "A brief summary demonstrating live Telegram integration testing."
    }

    try:
        # Perform real delivery to Telegram channel
        await deliver_episodes(
            compressed_files=files,
            content_data=content_data,
            story_summaries=story_summaries,
        )
    except Exception as e:
        pytest.fail(f"Integration delivery to Telegram failed! Error: {e}")
