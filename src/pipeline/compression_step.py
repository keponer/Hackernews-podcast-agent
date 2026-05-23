from typing import Any

from src.services.audio_converter import compress_audio
from src.services.audio_converter.models import CompressedAudio
from src.services.tts.models import AudioFile
from src.utils.logger import get_logger

logger = get_logger(__name__)


def compress_audio_files(
    audio_files: list[AudioFile], tracker: Any = None
) -> list[CompressedAudio]:
    """Phase 4: Compress WAV audio files to MP3.

    Takes the list of WAV AudioFile objects from Phase 3 and compresses
    each one to MP3 format. A failure in one file does not stop the rest.

    Args:
        audio_files: List of WAV AudioFile objects from TTS.
        tracker: Optional progress tracker dashboard.

    Returns:
        A list of CompressedAudio objects with MP3 bytes.
    """
    logger.info("Phase 4: Compressing %d audio files to MP3", len(audio_files))

    compressed_files: list[CompressedAudio] = []

    for audio_file in audio_files:
        if tracker:
            if audio_file.story_id is None:
                tracker.update_roundup_status("compress", "Compressing")
            else:
                tracker.update_status(audio_file.story_id, "compress", "Compressing")
        logger.info("Compressing '%s'...", audio_file.title)
        try:
            compressed = compress_audio(audio_file)
            compressed_files.append(compressed)
            size_mb = len(compressed.audio_bytes) / 1024 / 1024
            logger.info(
                "Successfully compressed '%s' (%s: %.2f MB -> %.2f MB)",
                audio_file.title,
                compressed.format,
                len(audio_file.audio_bytes) / 1024 / 1024,
                size_mb,
            )
            if tracker:
                if audio_file.story_id is None:
                    tracker.update_roundup_status("compress", f"✅ {size_mb:.1f}MB")
                else:
                    tracker.update_status(
                        audio_file.story_id, "compress", f"✅ {size_mb:.1f}MB"
                    )
        except Exception as e:
            logger.error("Failed to compress '%s': %s", audio_file.title, e)
            if tracker:
                if audio_file.story_id is None:
                    tracker.update_roundup_status("compress", "❌ Failed")
                else:
                    tracker.update_status(audio_file.story_id, "compress", "❌ Failed")

    logger.info(
        "Phase 4 complete! Compressed %d/%d audio files.",
        len(compressed_files),
        len(audio_files),
    )
    return compressed_files
