"""Audio Converter service package."""

from src.services.audio_converter.models import CompressedAudio
from src.services.audio_converter.service import compress_audio

__all__ = ["CompressedAudio", "compress_audio"]
