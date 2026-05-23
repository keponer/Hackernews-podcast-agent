import io
import wave
from typing import Any

from src.pipeline.models import GeneratedScripts
from src.services.tts import (
    generate_roundup_audio,
    generate_story_audio,
    manage_tts_server,
)
from src.services.tts.models import AudioFile
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _get_wav_duration_str(audio_bytes: bytes) -> str:
    """Helper to calculate WAV duration and return a formatted string."""
    try:
        with wave.open(io.BytesIO(audio_bytes), "rb") as wav:
            frames = wav.getnframes()
            rate = wav.getframerate()
            duration_secs = frames / float(rate)
            mins = int(duration_secs // 60)
            secs = int(duration_secs % 60)
            return f"{mins}m {secs}s"
    except Exception:
        return ""


def generate_audio(scripts: GeneratedScripts, tracker: Any = None) -> list[AudioFile]:
    """Phase 3: Synthesize audio from generated scripts.

    Converts the roundup script and all individual story scripts into
    audio files via TTS. A failure in one story script does not stop
    the rest from being generated.

    Args:
        scripts: GeneratedScripts payload from Phase 2.
        tracker: Optional progress tracker dashboard.

    Returns:
        A list of generated AudioFile objects.
    """
    logger.info("Phase 3: Synthesizing Audio for scripts")

    audio_files: list[AudioFile] = []

    with manage_tts_server():
        # 1. Generate Roundup Audio
        if tracker:
            tracker.update_roundup_status("audio", "Synthesizing")
        logger.info("Generating audio for Weekly Roundup")
        try:
            roundup_audio = generate_roundup_audio(script=scripts.roundup_script)
            audio_files.append(roundup_audio)
            size_mb = len(roundup_audio.audio_bytes) / 1024 / 1024
            dur_str = _get_wav_duration_str(roundup_audio.audio_bytes)
            dur_part = f", {dur_str}" if dur_str else ""
            logger.info(
                "Successfully generated Roundup audio (%.2f MB)",
                size_mb,
            )
            if tracker:
                tracker.update_roundup_status("audio", f"✅ {size_mb:.1f}MB{dur_part}")
        except Exception as e:
            logger.error("Failed to generate audio for Weekly Roundup: %s", e)
            if tracker:
                tracker.update_roundup_status("audio", "❌ Failed")

        # 2. Generate Individual Story Audio
        for script in scripts.story_scripts:
            if tracker:
                tracker.update_status(script.story_id, "audio", "Synthesizing")
            logger.info("Generating audio for story: %s", script.title)
            try:
                story_audio = generate_story_audio(script=script)
                audio_files.append(story_audio)
                size_mb = len(story_audio.audio_bytes) / 1024 / 1024
                dur_str = _get_wav_duration_str(story_audio.audio_bytes)
                dur_part = f", {dur_str}" if dur_str else ""
                logger.info(
                    "Successfully generated audio for story '%s' (%.2f MB)",
                    script.title,
                    size_mb,
                )
                if tracker:
                    tracker.update_status(
                        script.story_id, "audio", f"✅ {size_mb:.1f}MB{dur_part}"
                    )
            except Exception as e:
                logger.error(
                    "Failed to generate audio for story '%s': %s",
                    script.title,
                    e,
                )
                if tracker:
                    tracker.update_status(script.story_id, "audio", "❌ Failed")

    logger.info("Phase 3 complete! Generated %d audio files.", len(audio_files))
    return audio_files
