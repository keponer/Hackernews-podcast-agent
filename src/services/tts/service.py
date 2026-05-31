"""Service for generating podcast audio.

These functions wrap the TTSClient to provide a clean interface
for the weekly pipeline to synthesize audio.
"""

import hashlib

from src.services.scriptwriter.models import PodcastScript, RoundupScript
from src.services.tts.clients.client import get_client
from src.services.tts.models import AudioFile
from src.utils.cache import cache
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _get_audio_cache_key(prefix: str, script: PodcastScript | RoundupScript) -> str:
    """Generate cache key for synthesized audio based on script content hash."""
    script_hash = hashlib.sha256(script.model_dump_json().encode("utf-8")).hexdigest()
    return f"tts:{prefix}:{script_hash}"


def generate_story_audio(script: PodcastScript) -> AudioFile:
    """Convert a per-story podcast script to a WAV audio file.

    Checks cache by script content hash first. On a miss, synthesizes
    using the configured client and stores in cache.

    Args:
        script: The complete script containing dialogue turns for a single story.

    Returns:
        AudioFile containing the generated raw WAV bytes and metadata.
    """
    cache_key = _get_audio_cache_key("story", script)
    cached = cache.get_json(cache_key)
    if cached:
        logger.info("TTS audio cache hit for story: '%s'", script.title)
        return AudioFile.model_validate(cached)

    logger.info("Generating audio for story: %s", script.title)
    client = get_client()
    result = client.generate_audio(script, title=script.title)
    cache.set_json(cache_key, result.model_dump(mode="json"))
    return result


def generate_roundup_audio(script: RoundupScript) -> AudioFile:
    """Convert the weekly roundup podcast script to a WAV audio file.

    Checks cache by script content hash first. On a miss, synthesizes
    using the configured client and stores in cache.

    Args:
        script: The complete script sequence for the weekly roundup.

    Returns:
        AudioFile containing the generated raw WAV bytes and metadata.
    """
    cache_key = _get_audio_cache_key("roundup", script)
    cached = cache.get_json(cache_key)
    if cached:
        logger.info("TTS audio cache hit for Weekly Roundup")
        return AudioFile.model_validate(cached)

    logger.info("Generating audio for Weekly Roundup")
    client = get_client()
    result = client.generate_audio(script, title="Weekly Roundup")
    cache.set_json(cache_key, result.model_dump(mode="json"))
    return result

