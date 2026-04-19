"""Abstract base class and factory for Audio Converter clients."""

from abc import ABC, abstractmethod

from src.config.audio_converter_settings import audio_converter_settings
from src.services.audio_converter.models import CompressedAudio
from src.services.tts.models import AudioFile


class AudioConverterClient(ABC):
    """Interface for compressing audio files."""

    @abstractmethod
    def compress(self, audio_file: AudioFile) -> CompressedAudio:
        """Compress a WAV AudioFile to another format (typically MP3).

        Args:
            audio_file: The input WAV audio file.

        Returns:
            A CompressedAudio object containing the compressed bytes.
        """
        pass


def get_client() -> AudioConverterClient:
    """Factory yielding the correct AudioConverterClient based on settings.

    Returns:
        AudioConverterMockClient if MOCK_AUDIO_CONVERTER_SERVICES=True,
        else AudioConverterRealClient.
    """
    if audio_converter_settings.MOCK_AUDIO_CONVERTER_SERVICES:
        from src.services.audio_converter.clients.mock_client import (
            AudioConverterMockClient,
        )

        return AudioConverterMockClient()

    from src.services.audio_converter.clients.real_client import (
        AudioConverterRealClient,
    )

    return AudioConverterRealClient()
