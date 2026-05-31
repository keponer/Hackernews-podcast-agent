import hashlib

from src.services.audio_converter.clients.client import get_client
from src.services.audio_converter.models import CompressedAudio
from src.services.tts.models import AudioFile
from src.utils.cache import cache
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _get_compression_cache_key(audio_file: AudioFile) -> str:
    """Generate cache key for compressed audio based on input WAV bytes hash."""
    wav_hash = hashlib.sha256(audio_file.audio_bytes).hexdigest()
    return f"compress:{wav_hash}"


def compress_audio(audio_file: AudioFile) -> CompressedAudio:
    """Compress a WAV AudioFile to MP3 format.

    Checks cache by input WAV bytes hash first. On a miss, compresses
    using the configured client and stores in cache.

    Args:
        audio_file: The input WAV audio file object.

    Returns:
        CompressedAudio containing the MP3 bytes and bitrate information.
    """
    cache_key = _get_compression_cache_key(audio_file)
    cached = cache.get_json(cache_key)
    if cached:
        logger.info("Audio compression cache hit for: '%s'", audio_file.title)
        return CompressedAudio.model_validate(cached)

    logger.info("Compressing WAV audio for: '%s'", audio_file.title)
    client = get_client()
    result = client.compress(audio_file)
    cache.set_json(cache_key, result.model_dump(mode="json"))
    return result



