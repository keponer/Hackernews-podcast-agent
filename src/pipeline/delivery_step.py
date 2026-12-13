import asyncio
import datetime
import html
from typing import Any

from src.config.telegram_settings import telegram_settings
from src.pipeline.models import StoryContent
from src.services.audio_converter.models import CompressedAudio
from src.services.telegram.client import TelegramPublisher
from src.utils.cache import cache
from src.utils.logger import get_logger

logger = get_logger(__name__)


def build_roundup_caption(
    week: int,
    stories: list[tuple[str, str | None, str, int, str]],
) -> str:
    """Build a rich, HTML-formatted Telegram caption for the weekly roundup.

    Args:
        week: Calendar week number.
        stories: List of tuples (title, url, hn_url, story_id, summary).

    Returns:
        HTML string caption fitting within Telegram's 1024-character limit.
    """
    caption_header = (
        f"<b>Weekly Roundup - Week {week}</b>\n\n"
        f"Here are the top stories covered in this week's roundup:\n\n"
    )

    items = []
    for i, (title, url, hn_url, _, summary) in enumerate(stories, 1):
        escaped_title = html.escape(title)
        escaped_summary = html.escape(summary) if summary else ""

        # Limit summary length per story to keep the entire block compact
        if len(escaped_summary) > 80:
            escaped_summary = escaped_summary[:77] + "..."

        title_link = f'<a href="{url}">{escaped_title}</a>' if url else escaped_title
        hn_link = f'<a href="{hn_url}">Discussion</a>'

        item = f"{i}. {title_link} ({hn_link})"
        if escaped_summary:
            item += f"\n   <i>{escaped_summary}</i>"
        items.append(item)

    caption = caption_header + "\n".join(items)

    # If the caption exceeds 1000 characters (safe buffer below 1024 limit),
    # rebuild it in a highly compact format without any summaries
    if len(caption) > 1000:
        items_no_summary = []
        for i, (title, url, hn_url, _, _) in enumerate(stories, 1):
            escaped_title = html.escape(title)
            title_link = (
                f'<a href="{url}">{escaped_title}</a>' if url else escaped_title
            )
            hn_link = f'<a href="{hn_url}">Discussion</a>'
            items_no_summary.append(f"{i}. {title_link} ({hn_link})")
        caption = caption_header + "\n".join(items_no_summary)

    # If it is still too long, truncate items one by one and add ellipsis
    if len(caption) > 1000:
        while len(caption) > 950 and items_no_summary:
            items_no_summary.pop()
            caption = caption_header + "\n".join(items_no_summary) + "\n..."

    return caption


def build_story_caption(
    title: str,
    url: str | None,
    hn_url: str,
    summary: str,
) -> str:
    """Build a rich, HTML-formatted Telegram caption for an individual story.

    Args:
        title: The story title.
        url: The original article URL.
        hn_url: The Hacker News discussion thread URL.
        summary: A 1-sentence summary or hook.

    Returns:
        HTML string caption fitting within Telegram's 1024-character limit.
    """
    escaped_title = html.escape(title)
    escaped_summary = html.escape(summary) if summary else ""

    title_link = f'<a href="{url}">{escaped_title}</a>' if url else escaped_title
    hn_link = f'<a href="{hn_url}">Hacker News Discussion</a>'

    caption = f"<b>{title_link}</b>\n\n"
    if escaped_summary:
        caption += f"<i>{escaped_summary}</i>\n\n"
    caption += f"💬 {hn_link}"

    # Truncate summary if total caption length exceeds 1000 characters
    if len(caption) > 1000:
        # Subtract 3 for the '...' ellipsis we append
        base_len = len(f"<b>{title_link}</b>\n\n<i></i>\n\n💬 {hn_link}") + 3
        allowed_len = 1000 - base_len
        if allowed_len > 10:
            caption = (
                f"<b>{title_link}</b>\n\n"
                f"<i>{escaped_summary[:allowed_len]}...</i>\n\n"
                f"💬 {hn_link}"
            )
        else:
            caption = f"<b>{title_link}</b>\n\n💬 {hn_link}"

    return caption


async def deliver_episodes(
    compressed_files: list[CompressedAudio],
    content_data: list[StoryContent] | None = None,
    story_summaries: dict[int, str] | None = None,
    tracker: Any = None,
    session_id: str | None = None,
) -> None:
    """
    Delivers the generated podcast episodes to the configured Telegram channel.

    This step iterates through the compressed audio files and uploads each to
    Telegram if delivery is enabled in settings. If content_data and
    story_summaries are provided, rich HTML show notes and captions are
    compiled and uploaded as well.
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
        if tracker:
            if audio.story_id is None:
                tracker.update_roundup_status("delivery", "Delivering")
            else:
                tracker.update_status(audio.story_id, "delivery", "Delivering")

        caption = None

        if audio.story_id is None:
            # It's a roundup
            title = f"Weekly Roundup - Week {week}"
            if content_data:
                stories_info = []
                for item in content_data:
                    s_id = item.story.id
                    s_title = item.story.title
                    s_url = item.story.url
                    s_hn_url = f"https://news.ycombinator.com/item?id={s_id}"
                    s_summary = ""
                    if story_summaries and s_id in story_summaries:
                        s_summary = story_summaries[s_id]
                    stories_info.append((s_title, s_url, s_hn_url, s_id, s_summary))
                caption = build_roundup_caption(week, stories_info)
        else:
            # It's an individual story episode
            title = audio.title
            if content_data:
                matching_item = next(
                    (item for item in content_data if item.story.id == audio.story_id),
                    None,
                )
                if matching_item:
                    s_url = matching_item.story.url
                    s_hn_url = f"https://news.ycombinator.com/item?id={audio.story_id}"
                    s_summary = ""
                    if story_summaries and audio.story_id in story_summaries:
                        s_summary = story_summaries[audio.story_id]
                    caption = build_story_caption(
                        matching_item.story.title, s_url, s_hn_url, s_summary
                    )

        logger.info("[%d/%d] Delivering: %s", i + 1, len(compressed_files), title)

        # Check if already delivered in this session
        if session_id and cache.is_delivered(session_id, audio.filename):
            logger.info(
                "Episode already delivered in session %s: %s (Skipping)",
                session_id,
                audio.filename,
            )
            if tracker:
                if audio.story_id is None:
                    tracker.update_roundup_status("delivery", "✅ Sent (Cached)")
                else:
                    tracker.update_status(
                        audio.story_id, "delivery", "✅ Sent (Cached)"
                    )
            continue

        max_attempts = telegram_settings.TELEGRAM_RETRY_ATTEMPTS
        retry_delay = telegram_settings.TELEGRAM_RETRY_DELAY

        for attempt in range(max_attempts):
            if tracker:
                status_str = (
                    "Delivering"
                    if attempt == 0
                    else f"Delivering (Attempt {attempt + 1}/{max_attempts})"
                )
                if audio.story_id is None:
                    tracker.update_roundup_status("delivery", status_str)
                else:
                    tracker.update_status(audio.story_id, "delivery", status_str)

            try:
                await publisher.publish_audio(
                    audio_bytes=audio.audio_bytes,
                    filename=audio.filename,
                    title=title,
                    performer="HN Weekly Podcast",
                    caption=caption,
                )
                if session_id:
                    cache.mark_delivered(session_id, audio.story_id, audio.filename)
                if tracker:
                    if audio.story_id is None:
                        tracker.update_roundup_status("delivery", "✅ Sent")
                    else:
                        tracker.update_status(audio.story_id, "delivery", "✅ Sent")
                break
            except Exception as e:
                logger.warning(
                    "Attempt %d/%d failed to deliver audio '%s' to Telegram: %s",
                    attempt + 1,
                    max_attempts,
                    title,
                    e,
                )
                if attempt < max_attempts - 1:
                    await asyncio.sleep(retry_delay)
                else:
                    logger.error(
                        "Failed to deliver audio '%s' after %d attempts: %s",
                        title,
                        max_attempts,
                        e,
                    )
                    if tracker:
                        if audio.story_id is None:
                            tracker.update_roundup_status("delivery", "❌ Failed")
                        else:
                            tracker.update_status(
                                audio.story_id, "delivery", "❌ Failed"
                            )
                    raise

        # 2-second sleep between uploads to avoid rate limits as requested
        if i < len(compressed_files) - 1:
            logger.debug("Sleeping 2 seconds before next upload...")
            await asyncio.sleep(2)

    logger.info("Telegram delivery phase completed.")
