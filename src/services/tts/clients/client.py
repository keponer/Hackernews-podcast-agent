"""Abstract base class and factory for TTS clients."""

from abc import ABC, abstractmethod

from src.config.tts_settings import tts_settings
from src.services.scriptwriter.models import PodcastScript, RoundupScript
from src.services.tts.models import AudioFile


class TTSClient(ABC):
    """Interface for generating audio from podcast scripts."""

    @abstractmethod
    def generate_audio(
        self, script: PodcastScript | RoundupScript, title: str
    ) -> AudioFile:
        """Convert a podcast script into a WAV audio file.

        Args:
            script: The complete script containing dialogue turns.
            title: Title of the episode, used to build a sensible filename.

        Returns:
            An AudioFile domain object containing the raw WAV bytes and metadata.
        """
        pass


def get_client() -> TTSClient:
    """Factory function yielding the correct TTSClient implementation based on settings.

    Returns:
        TTSMockClient if MOCK_TTS_SERVICES=True, else TTSRealClient.
    """
    if tts_settings.MOCK_TTS_SERVICES:
        from src.services.tts.clients.mock_client import TTSMockClient

        return TTSMockClient()

    from src.services.tts.clients.real_client import TTSRealClient

    return TTSRealClient()
