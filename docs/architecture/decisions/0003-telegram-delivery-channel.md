# Architecture Decision Record: 0003 — Telegram Delivery Channel

## Status
Proposed

## Context
After the pipeline generates the 11 weekly podcast audio files (1 roundup + 10 per-story episodes), there is currently no automated delivery mechanism. We want listeners to receive new episodes automatically without having to check a local directory.

Telegram was identified as a strong candidate because:
- It has a mature, well-documented Bot API for automation
- Channels support unlimited subscribers with one-way broadcast semantics
- Native audio player support renders podcast files with title, performer, and duration metadata
- No hosting costs — Telegram stores and serves the files
- Cross-platform availability (mobile, desktop, web)

## Decision
Use a **Telegram Channel** as the distribution destination, powered by a **Telegram Bot** as the automation engine that publishes episodes programmatically after each pipeline run.

## Architecture

### How Channel + Bot Work Together

| Component         | Role                                          |
|-------------------|-----------------------------------------------|
| **Telegram Channel** | Public (or private) broadcast feed where subscribers listen to episodes |
| **Telegram Bot**     | Automated agent that posts audio files to the channel via the Bot API |

The bot is added as an **administrator** of the channel with "Post Messages" permission. After the audio generation step completes, a new **delivery step** in the pipeline calls the Bot API to publish each episode.

### Data Flow

```
Pipeline: audio_step
    ↓  (11 .wav files saved to OUTPUT_DIR)
Pipeline: delivery_step (NEW)
    ↓  calls Telegram Bot API → sendAudio
Telegram Channel
    ↓  (subscribers receive episodes)
Listeners
```

## Setup Guide

### 1. Create the Bot (one-time)

1. Open Telegram and search for `@BotFather`
2. Send `/newbot`
3. Follow prompts to set a display name (e.g. "HN Podcast Bot")
4. Choose a username ending in `bot` (e.g. `hn_podcast_weekly_bot`)
5. **Copy the HTTP API token** — store it securely (this becomes the `TELEGRAM_BOT_TOKEN` env var)

### 2. Create the Channel (one-time)

1. In Telegram → New Channel
2. Set a name (e.g. "HackerNews Weekly Podcast") and optional description
3. Choose **Public** (with a username like `@hn_weekly_podcast`) or **Private**
4. Note the channel identifier:
   - Public channels: use `@channel_username` as `chat_id`
   - Private channels: use the numerical chat ID (get it by forwarding a channel message to `@userinfobot` or similar)

### 3. Add the Bot as Channel Admin

1. Open Channel Info → Administrators → Add Admin
2. Search for your bot's username
3. Grant **"Post Messages"** permission (minimum required)
4. Save

### 4. Configure the Project

Add to `.env`:
```
TELEGRAM_BOT_TOKEN=123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11
TELEGRAM_CHANNEL_ID=@hn_weekly_podcast
```

## Bot API: `sendAudio`

The `sendAudio` method is the correct choice for podcast files. It renders them in Telegram's native music player with metadata — as opposed to `sendVoice` (circular voice bubbles) or `sendDocument` (raw file attachments).

### Key Parameters

| Parameter              | Required | Description                                    |
|------------------------|----------|------------------------------------------------|
| `chat_id`              | ✅       | Channel username (`@name`) or numeric ID       |
| `audio`                | ✅       | File path, `file_id`, or HTTP URL              |
| `caption`              | ❌       | Episode description (max 1024 chars after parsing) |
| `parse_mode`           | ❌       | `HTML` or `MarkdownV2` for caption formatting  |
| `title`                | ❌       | Track name shown in the player                 |
| `performer`            | ❌       | Artist/performer shown in the player           |
| `duration`             | ❌       | Duration in seconds                            |
| `thumbnail`            | ❌       | Album art (JPEG, < 200 KB)                     |
| `disable_notification` | ❌       | Send silently (no push notification)           |

### File Size Limits

| Method                     | Max File Size |
|----------------------------|---------------|
| Public Bot API (`api.telegram.org`) | **50 MB**     |
| Local Bot API Server       | **2000 MB (2 GB)** |

**Impact on our project:** Our `.wav` files for 15-20 minute episodes could exceed 50 MB (uncompressed 16-bit 24kHz mono WAV ≈ 2.7 MB/min → ~41-54 MB for a 15-20 min episode). This is borderline. Two mitigation options:

1. **Convert to MP3/OGG before upload** — Compression typically yields 1-2 MB/min, well under the 50 MB limit. Recommended.
2. **Run a Local Bot API Server** — Self-host `tdlib/telegram-bot-api` with the `--local` flag to raise the limit to 2 GB. More complex but avoids transcoding.

> **Recommendation:** Add an MP3 encoding step (via `ffmpeg` or `pydub`) before upload. This reduces file sizes by ~90%, speeds up uploads, and keeps the architecture simple.

### `file_id` Reuse

After the first upload, Telegram returns a unique `file_id`. Storing this allows re-sending the same file instantly without re-uploading — useful for re-posts or cross-posting to multiple channels.

## Recommended Python Library

### `python-telegram-bot` (PTB)

- **Async-first** (`asyncio`) — fits our pipeline's async architecture
- **Well-maintained** — actively developed, supports latest Bot API
- **Install:** `pip install python-telegram-bot`

### Minimal Integration Example

```python
import asyncio
from pathlib import Path
from telegram import Bot
from telegram.constants import ParseMode


async def publish_episode(
    token: str,
    channel_id: str,
    audio_path: Path,
    title: str,
    performer: str = "HN Weekly Podcast",
    caption: str | None = None,
) -> str:
    """Publish a single episode to the Telegram channel.

    Returns the file_id for potential reuse.
    """
    bot = Bot(token=token)

    with open(audio_path, "rb") as audio_file:
        message = await bot.send_audio(
            chat_id=channel_id,
            audio=audio_file,
            title=title,
            performer=performer,
            caption=caption,
            parse_mode=ParseMode.HTML if caption else None,
        )

    return message.audio.file_id
```

## Integration with the Pipeline

### New Components

| Component | Path | Purpose |
|-----------|------|---------|
| **Telegram publisher tool** | `src/tools/telegram/` | Wraps the Bot API: auth, `sendAudio`, error handling, retries |
| **Delivery step** | `src/pipeline/delivery_step.py` | Iterates over generated audio files and publishes each to the channel |
| **Config** | `src/config/telegram_settings.py` | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHANNEL_ID`, enable/disable toggle |

### Pipeline Orchestrator Change

```python
# src/pipeline/orchestrator.py  (conceptual)

async def run():
    stories = await content_step(...)
    scripts = await podcast_step(stories)
    audio_files = await audio_step(scripts)
    await delivery_step(audio_files)  # ← NEW
```

### Error Handling Considerations

- **Retry with backoff** — Telegram rate-limits bots (30 messages/sec to different chats, 1 msg/sec to the same chat). Space uploads ~2 seconds apart.
- **Graceful degradation** — If delivery fails, audio files are still saved locally. The delivery step should log failures and continue with remaining episodes.
- **Idempotency** — Track which episodes have been published (e.g., a simple JSON manifest) to avoid duplicate posts on retry.

## Alternatives Considered

| Alternative | Pros | Cons | Verdict |
|-------------|------|------|---------|
| **Telegram Bot (direct messages)** | Two-way interaction, per-user customisation | Requires users to start a conversation; no broadcast semantics | ❌ Channel is better for broadcast |
| **RSS feed + podcast hosting** | Standard podcast distribution | Requires hosting, more complex setup | Future enhancement, not mutually exclusive |
| **Email delivery** | Universal reach | Attachment size limits, spam filters, no native player | ❌ Poor UX for audio |
| **Discord webhook** | Easy setup | Smaller ecosystem for podcasts, no native audio player | ❌ Telegram is more suitable |

## Consequences

- A new `python-telegram-bot` dependency will be added to the project
- Two new environment variables (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHANNEL_ID`) are required for delivery
- The pipeline orchestrator gains a fourth step (`delivery_step`) after `audio_step`
- An audio compression step (WAV → MP3) should be introduced before upload to stay within the 50 MB API limit
- Delivery should be **opt-in** (disabled by default via config toggle) so the pipeline can still run without Telegram credentials

## Open Questions

1. **Audio format for upload** — Should we convert WAV → MP3 before uploading, or keep WAV and use a Local Bot API Server? (Recommendation: MP3 conversion)
2. **Episode captions** — What metadata should appear in the caption? Story title + link? Full summary?
3. **Notification strategy** — Should episodes post silently, or trigger push notifications for all 11?
4. **Channel visibility** — Public channel (discoverable via search) or private (invite-link only)?
5. **Thumbnail/cover art** — Should we generate or provide a static podcast cover image for the audio player?
