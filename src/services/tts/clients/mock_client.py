"""Mock implementation of the TTS client for testing and local dev."""

import re

from src.services.scriptwriter.models import PodcastScript, RoundupScript
from src.services.tts.clients.client import TTSClient
from src.services.tts.models import AudioFile
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _slugify(text: str) -> str:
    """Simple stdlib slugify to avoid adding a new project dependency."""
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"[\s_-]+", "-", text).strip("-")


class TTSMockClient(TTSClient):
    """Mock TTS client that returns valid in-memory WAV bytes immediately.

    Used when MOCK_TTS_SERVICES=true to allow end-to-end testing of the pipeline
    without waiting for heavy TTS inference or requiring a local VibeVoice server.
    """

    def generate_audio(
        self, script: PodcastScript | RoundupScript, title: str
    ) -> AudioFile:
        """Return a deterministic mock AudioFile with a minimal valid WAV header."""
        logger.info(f"[MOCK] Generating audio for '{title}'")

        # Create a minimal but technically valid 44-byte WAV header
        # (Won't play sound, but format-checkers and file writes will accept it)
        mock_wav_bytes = (
            b"RIFF$\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00"
            b"D\xac\x00\x00\x88X\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00"
        )

        story_id = script.story_id if isinstance(script, PodcastScript) else None
        slug = _slugify(title)
        filename = f"{story_id}-{slug}.wav" if story_id else "roundup.wav"

        return AudioFile(
            story_id=story_id,
            title=title,
            audio_bytes=mock_wav_bytes,
            filename=filename,
        )
