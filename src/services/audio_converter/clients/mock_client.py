"""Mock implementation of the Audio Converter client."""

from src.config.audio_converter_settings import audio_converter_settings
from src.services.audio_converter.clients.client import AudioConverterClient
from src.services.audio_converter.models import CompressedAudio
from src.services.tts.models import AudioFile
from src.utils.logger import get_logger

logger = get_logger(__name__)


class AudioConverterMockClient(AudioConverterClient):
    """Mock client that returns fake MP3 bytes."""

    def compress(self, audio_file: AudioFile) -> CompressedAudio:
        """Return a deterministic mock MP3 file."""
        logger.info(f"[MOCK] Compressing '{audio_file.title}' to MP3")

        # Fake MP3 bytes (made roughly 10KB so it doesn't look completely empty,
        # which can confuse testers)
        mock_mp3_bytes = (
            b"ID3\x03\x00\x00\x00\x00\x00\x00"
            + audio_file.audio_bytes[:10]
            + b"\x00" * 10240
        )

        new_filename = audio_file.filename.replace(".wav", ".mp3")
        if new_filename == audio_file.filename:
            new_filename += ".mp3"

        return CompressedAudio(
            story_id=audio_file.story_id,
            title=audio_file.title,
            audio_bytes=mock_mp3_bytes,
            filename=new_filename,
            format="mp3",
            bitrate=audio_converter_settings.AUDIO_CONVERTER_BITRATE,
        )
