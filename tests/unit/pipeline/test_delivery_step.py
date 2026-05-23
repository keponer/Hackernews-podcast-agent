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


@pytest.mark.asyncio
async def test_deliver_episodes_rich_captions() -> None:
    """Test that deliver_episodes generates HTML rich captions when data is provided."""
    from src.pipeline.models import StoryContent
    from src.services.hackernews.models import Story

    with patch("src.pipeline.delivery_step.telegram_settings") as mock_settings:
        mock_settings.ENABLE_TELEGRAM_DELIVERY = True
        mock_settings.TELEGRAM_BOT_TOKEN = "token"
        mock_settings.TELEGRAM_CHANNEL_ID = "@channel"

        mock_publisher = MagicMock()
        mock_publisher.publish_audio = AsyncMock()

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

        # Story data matching the ID in the files
        stories = [
            StoryContent(
                story=Story(
                    id=123,
                    title="Test & Learn",  # Ampersand to verify HTML escaping
                    url="http://example.com/test",
                    by="author",
                    type="story",
                    score=99,
                    descendants=45,
                )
            )
        ]
        story_summaries = {123: "This is a brief summary description."}

        with (
            patch(
                "src.pipeline.delivery_step.TelegramPublisher",
                return_value=mock_publisher,
            ),
            patch("src.pipeline.delivery_step.asyncio.sleep", AsyncMock()),
        ):
            await deliver_episodes(
                files, content_data=stories, story_summaries=story_summaries
            )

            assert mock_publisher.publish_audio.call_count == 2

            # Check roundup call arguments
            roundup_call = mock_publisher.publish_audio.call_args_list[0]
            roundup_caption = roundup_call.kwargs["caption"]
            assert "Weekly Roundup" in roundup_caption
            # Title has escaped ampersand
            assert "Test &amp; Learn" in roundup_caption
            assert "This is a brief summary description." in roundup_caption

            # Check story call arguments
            story_call = mock_publisher.publish_audio.call_args_list[1]
            story_caption = story_call.kwargs["caption"]
            assert "Test &amp; Learn" in story_caption
            assert "This is a brief summary description." in story_caption
            assert "Hacker News Discussion" in story_caption


def test_build_captions_truncation_logic() -> None:
    """Test that caption builders truncate summaries if they exceed length limit."""
    from src.pipeline.delivery_step import build_roundup_caption, build_story_caption

    # 1. Individual story caption truncation
    long_summary = "A" * 2000
    caption = build_story_caption(
        title="Long Story",
        url="http://example.com",
        hn_url="https://news.ycombinator.com/item?id=1",
        summary=long_summary,
    )
    assert len(caption) <= 1000
    assert caption.endswith(
        '...</i>\n\n💬 <a href="https://news.ycombinator.com/item?id=1">'
        "Hacker News Discussion</a>"
    )

    # 2. Roundup caption truncation (with summaries)
    stories: list[tuple[str, str | None, str, int, str]] = [
        (
            "Story 1",
            "http://example.com",
            "https://news.ycombinator.com/item?id=1",
            1,
            long_summary,
        )
    ]
    caption_roundup = build_roundup_caption(week=1, stories=stories)
    assert len(caption_roundup) <= 1000
