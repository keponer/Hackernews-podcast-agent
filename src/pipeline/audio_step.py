"""Pipeline Step 3: Audio Generation."""

from src.pipeline.models import GeneratedScripts
from src.tools.tts.models import AudioFile
from src.tools.tts.tools import generate_roundup_audio, generate_story_audio
from src.utils.logger import get_logger

logger = get_logger(__name__)


def generate_audio(scripts: GeneratedScripts) -> list[AudioFile]:
    """Phase 3: Synthesize audio from generated scripts.

    Converts the roundup script and all individual story scripts into
    audio files via TTS. A failure in one story script does not stop
    the rest from being generated.

    Args:
        scripts: GeneratedScripts payload from Phase 2.

    Returns:
        A list of generated AudioFile objects.
    """
    logger.info("Phase 3: Synthesizing Audio for scripts")

    audio_files: list[AudioFile] = []

    # 1. Generate Roundup Audio
    logger.info("Generating audio for Weekly Roundup")
    try:
        roundup_audio = generate_roundup_audio.invoke(
            {"script": scripts.roundup_script}
        )
        audio_files.append(roundup_audio)
    except Exception as e:
        logger.error("Failed to generate audio for Weekly Roundup: %s", e)

    # 2. Generate Individual Story Audio
    for script in scripts.story_scripts:
        logger.info("Generating audio for story: %s", script.title)
        try:
            story_audio = generate_story_audio.invoke({"script": script})
            audio_files.append(story_audio)
        except Exception as e:
            logger.error("Failed to generate audio for story '%s': %s", script.title, e)

    logger.info("Phase 3 complete! Generated %d audio files.", len(audio_files))
    return audio_files
