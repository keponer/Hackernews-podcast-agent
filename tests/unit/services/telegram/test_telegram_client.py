from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from telegram.error import TelegramError

from src.services.telegram.client import TelegramPublisher


@pytest.mark.asyncio
async def test_publish_audio_success() -> None:
    """Test successful audio publication to Telegram."""
    mock_bot = MagicMock()
    mock_bot.send_audio = AsyncMock()

    mock_message = MagicMock()
    mock_message.audio.file_id = "test_file_id"
    mock_bot.send_audio.return_value = mock_message

    with patch("src.services.telegram.client.Bot", return_value=mock_bot):
        publisher = TelegramPublisher(token="fake_token", channel_id="@fake_channel")
        file_id = await publisher.publish_audio(
            audio_bytes=b"fake_audio",
            filename="test.mp3",
            title="Test Title",
            performer="Test Performer",
            caption="Test Caption",
        )

    assert file_id == "test_file_id"
    mock_bot.send_audio.assert_called_once()
    args, kwargs = mock_bot.send_audio.call_args
    assert kwargs["chat_id"] == "@fake_channel"
    assert kwargs["audio"] == b"fake_audio"
    assert kwargs["title"] == "Test Title"
    assert kwargs["performer"] == "Test Performer"
    assert kwargs["caption"] == "Test Caption"


@pytest.mark.asyncio
async def test_publish_audio_failure() -> None:
    """Test handling of TelegramError during publication."""
    mock_bot = MagicMock()
    mock_bot.send_audio = AsyncMock(side_effect=TelegramError("Test error"))

    with patch("src.services.telegram.client.Bot", return_value=mock_bot):
        publisher = TelegramPublisher(token="fake_token", channel_id="@fake_channel")
        with pytest.raises(TelegramError):
            await publisher.publish_audio(
                audio_bytes=b"fake_audio", filename="test.mp3", title="Test Title"
            )

    mock_bot.send_audio.assert_called_once()


@pytest.mark.asyncio
async def test_publish_audio_missing_credentials() -> None:
    """Test behavior when credentials are missing."""
    publisher = TelegramPublisher(token="", channel_id="")
    file_id = await publisher.publish_audio(
        audio_bytes=b"fake_audio", filename="test.mp3", title="Test Title"
    )
    assert file_id is None
