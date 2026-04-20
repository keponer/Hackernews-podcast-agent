"""Pipeline Step 4: Audio Compression."""

from src.services.audio_converter import compress_audio
from src.services.audio_converter.models import CompressedAudio
from src.services.tts.models import AudioFile
from src.utils.logger import get_logger

logger = get_logger(__name__)


def compress_audio_files(audio_files: list[AudioFile]) -> list[CompressedAudio]:
    """Phase 4: Compress WAV audio files to MP3.

    Takes the list of WAV AudioFile objects from Phase 3 and compresses
    each one to MP3 format. A failure in one file does not stop the rest.

    Args:
        audio_files: List of WAV AudioFile objects from TTS.

    Returns:
        A list of CompressedAudio objects with MP3 bytes.
    """
    logger.info("Phase 4: Compressing %d audio files to MP3", len(audio_files))

    compressed_files: list[CompressedAudio] = []

    for audio_file in audio_files:
        logger.info("Compressing '%s'...", audio_file.title)
        try:
            compressed = compress_audio(audio_file)
            compressed_files.append(compressed)
        except Exception as e:
            logger.error("Failed to compress '%s': %s", audio_file.title, e)

    logger.info(
        "Phase 4 complete! Compressed %d/%d audio files.",
        len(compressed_files),
        len(audio_files),
    )
    return compressed_files
