"""Integration test for the Telegram Publisher client."""

from pathlib import Path

import pytest

from src.config.telegram_settings import telegram_settings
from src.services.telegram.client import TelegramPublisher


@pytest.mark.integration
@pytest.mark.asyncio
async def test_real_publisher_uploads_audio() -> None:
    """Verify that the TelegramPublisher can successfully upload an mp3 file."""

    # Check if credentials are set
    if (
        not telegram_settings.TELEGRAM_BOT_TOKEN
        or not telegram_settings.TELEGRAM_CHANNEL_ID
    ):
        pytest.skip(
            "Test requires TELEGRAM_BOT_TOKEN and TELEGRAM_CHANNEL_ID to be set in .env"
        )

    mp3_path = Path("tests/resources/podcast/roundup.mp3")
    if not mp3_path.exists():
        pytest.skip(f"Test requires {mp3_path} to exist.")

    audio_bytes = mp3_path.read_bytes()

    publisher = TelegramPublisher(
        token=telegram_settings.TELEGRAM_BOT_TOKEN,
        channel_id=telegram_settings.TELEGRAM_CHANNEL_ID,
    )

    try:
        file_id = await publisher.publish_audio(
            audio_bytes=audio_bytes,
            filename="roundup.mp3",
            title="Integration Test Upload",
            performer="Automated Tester",
            caption="This is an automated test upload from the integration test suite.",
        )
    except Exception as e:
        pytest.fail(f"Telegram upload failed! Error: {e}")

    assert file_id is not None
    assert isinstance(file_id, str)
    assert len(file_id) > 0
