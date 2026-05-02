"""Real implementation of the TTS client hitting a local OpenAI-compatible server."""

import re

import httpx
from openai import OpenAI

from src.config.tts_settings import tts_settings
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


class TTSRealClient(TTSClient):
    """Client that communicates with the local VibeVoice HTTP server.

    Connects to the server running (typically via spike_vibevoice.py serve)
    at tts_settings.TTS_ENDPOINT. It builds a plain-text script from the
    dialogue turns and uses the standard OpenAI SDK to request the audio stream.
    """

    def __init__(self) -> None:
        """Initialize the SDK client pointing at the local server."""
        super().__init__()
        # A real API key isn't needed for the local spike server
        # We use a long timeout for TTS generation as it can be slow
        self.client = OpenAI(
            base_url=tts_settings.TTS_ENDPOINT,
            api_key="local-tts-key-not-used",
            timeout=tts_settings.TTS_TIMEOUT,
            http_client=httpx.Client(timeout=tts_settings.TTS_TIMEOUT),
        )

    def _format_script_text(self, script: PodcastScript | RoundupScript) -> str:
        """Convert a sequence of DialogueTurn objects into a continuous string."""
        # For Qwen3-TTS-12Hz-1.7B-CustomVoice, we don't want the speaker names
        # included in the text as the model handles voices differently.
        if tts_settings.TTS_MODEL == "Qwen3-TTS-12Hz-1.7B-CustomVoice":
            logger.info("Script for Qwen3-TTS-12Hz-1.7B-CustomVoice sent")
            return script.model_dump_json()

        # For VibeVoice, the script formatting is handled cleanly at the server
        # level, but we concatenate the lines with newlines so natural pauses
        # are respected in generation.
        return "\n\n".join(f"{turn.speaker}: {turn.text}" for turn in script.dialogue)

    def generate_audio(
        self, script: PodcastScript | RoundupScript, title: str
    ) -> AudioFile:
        """Send the script to the local TTS server and return the WAV AudioFile.

        Args:
            script: The complete script containing dialogue turns.
            title: Title of the episode.

        Returns:
            AudioFile object containing the raw WAV bytes.
        """
        logger.info(f"Generating audio via real TTS client for '{title}'...")

        text_input = self._format_script_text(script)
        logger.info(
            "Transcript formatted for TTS (length: %d characters)", len(text_input)
        )

        # Call the local OpenAI-compatible endpoint
        response = self.client.audio.speech.create(
            model=tts_settings.TTS_MODEL,
            voice=tts_settings.TTS_VOICE,
            input=text_input,
            speed=tts_settings.TTS_SPEED,
            response_format="wav",  # VibeVoice spike relies on "wav"
        )

        audio_bytes = response.read()
        logger.info(
            "Successfully generated %d bytes of audio for '%s'", len(audio_bytes), title
        )

        story_id = script.story_id if isinstance(script, PodcastScript) else None
        slug = _slugify(title)
        filename = f"{story_id}-{slug}.wav" if story_id else "roundup.wav"

        return AudioFile(
            story_id=story_id,
            title=title,
            audio_bytes=audio_bytes,
            filename=filename,
        )
