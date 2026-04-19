"""Service for compressing audio files.

This function wraps the AudioConverterClient to provide a clean interface
for the pipeline to compress WAV files into MP3 format.
"""

from src.services.audio_converter.clients.client import get_client
from src.services.audio_converter.models import CompressedAudio
from src.services.tts.models import AudioFile


def compress_audio(audio_file: AudioFile) -> CompressedAudio:
    """Compress a WAV AudioFile to MP3 format.

    Takes a generated WAV audio file and returns a CompressedAudio object
    containing the MP3 bytes and updated metadata.

    Args:
        audio_file: The input WAV audio file object.

    Returns:
        CompressedAudio containing the MP3 bytes and bitrate information.
    """
    client = get_client()
    return client.compress(audio_file)
