from unittest.mock import AsyncMock, MagicMock, call, patch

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


@pytest.mark.asyncio
async def test_deliver_episodes_retries_on_failure() -> None:
    """Test that delivery retries configured times and raises on failure."""
    with patch("src.pipeline.delivery_step.telegram_settings") as mock_settings:
        mock_settings.ENABLE_TELEGRAM_DELIVERY = True
        mock_settings.TELEGRAM_BOT_TOKEN = "token"
        mock_settings.TELEGRAM_CHANNEL_ID = "@channel"
        mock_settings.TELEGRAM_RETRY_ATTEMPTS = 3
        mock_settings.TELEGRAM_RETRY_DELAY = 0.01

        mock_publisher = MagicMock()
        mock_publisher.publish_audio = AsyncMock(
            side_effect=RuntimeError("Upload timed out")
        )

        files = [
            CompressedAudio(
                story_id=123,
                title="Story 123",
                audio_bytes=b"bytes",
                filename="story.mp3",
                bitrate="192k",
            )
        ]

        mock_tracker = MagicMock()

        with (
            patch(
                "src.pipeline.delivery_step.TelegramPublisher",
                return_value=mock_publisher,
            ),
            patch(
                "src.pipeline.delivery_step.asyncio.sleep", AsyncMock()
            ) as mock_sleep,
        ):
            with pytest.raises(RuntimeError, match="Upload timed out"):
                await deliver_episodes(files, tracker=mock_tracker)

            # Check that publish_audio was called exactly 3 times
            assert mock_publisher.publish_audio.call_count == 3

            # Check that sleep was called 2 times (between 3 attempts)
            assert mock_sleep.call_count == 2
            mock_sleep.assert_has_calls([call(0.01), call(0.01)])

            # Check tracker updates
            mock_tracker.update_status.assert_any_call(123, "delivery", "Delivering")
            mock_tracker.update_status.assert_any_call(
                123, "delivery", "Delivering (Attempt 2/3)"
            )
            mock_tracker.update_status.assert_any_call(
                123, "delivery", "Delivering (Attempt 3/3)"
            )
            mock_tracker.update_status.assert_any_call(123, "delivery", "❌ Failed")


@pytest.mark.asyncio
async def test_deliver_episodes_success_after_retry() -> None:
    """Test that delivery succeeds if a subsequent retry succeeds."""
    with patch("src.pipeline.delivery_step.telegram_settings") as mock_settings:
        mock_settings.ENABLE_TELEGRAM_DELIVERY = True
        mock_settings.TELEGRAM_BOT_TOKEN = "token"
        mock_settings.TELEGRAM_CHANNEL_ID = "@channel"
        mock_settings.TELEGRAM_RETRY_ATTEMPTS = 3
        mock_settings.TELEGRAM_RETRY_DELAY = 0.01

        mock_publisher = MagicMock()
        mock_publisher.publish_audio = AsyncMock(
            side_effect=[RuntimeError("Temporary Timeout"), "file_id_123"]
        )

        files = [
            CompressedAudio(
                story_id=123,
                title="Story 123",
                audio_bytes=b"bytes",
                filename="story.mp3",
                bitrate="192k",
            )
        ]

        mock_tracker = MagicMock()

        with (
            patch(
                "src.pipeline.delivery_step.TelegramPublisher",
                return_value=mock_publisher,
            ),
            patch(
                "src.pipeline.delivery_step.asyncio.sleep", AsyncMock()
            ) as mock_sleep,
        ):
            await deliver_episodes(files, tracker=mock_tracker)

            # Check that publish_audio was called exactly 2 times
            assert mock_publisher.publish_audio.call_count == 2
            mock_sleep.assert_called_once_with(0.01)

            # Check tracker updates
            mock_tracker.update_status.assert_any_call(123, "delivery", "Delivering")
            mock_tracker.update_status.assert_any_call(
                123, "delivery", "Delivering (Attempt 2/3)"
            )
            mock_tracker.update_status.assert_any_call(123, "delivery", "✅ Sent")


@pytest.mark.asyncio
async def test_deliver_episodes_resume_support() -> None:
    """Test that deliver_episodes skips already delivered files and marks new ones as delivered."""
    from src.utils.cache import cache

    # Ensure in-memory database is set up
    cache.db_path = ":memory:"
    cache.conn = None
    cache._init_db()
    cache.clear()

    # Pre-mark roundup as delivered
    session_id = "test_session_resume"
    cache.mark_delivered(session_id, story_id=None, filename="roundup.mp3")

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

        with (
            patch(
                "src.pipeline.delivery_step.TelegramPublisher",
                return_value=mock_publisher,
            ),
            patch("src.pipeline.delivery_step.asyncio.sleep", AsyncMock()),
        ):
            await deliver_episodes(files, session_id=session_id)

            # publish_audio should only be called once (for story.mp3, skipping roundup.mp3)
            assert mock_publisher.publish_audio.call_count == 1
            call_kwargs = mock_publisher.publish_audio.call_args.kwargs
            assert call_kwargs["filename"] == "story.mp3"

            # story.mp3 should now be marked as delivered in cache
            assert cache.is_delivered(session_id, "story.mp3")
            assert cache.is_delivered(session_id, "roundup.mp3")

