"""Real implementation of the Audio Converter client using pydub."""

import io

try:
    from pydub import AudioSegment
except ImportError:
    # We will add this to pyproject.toml, but for local env safety:
    AudioSegment = None

from src.config.audio_converter_settings import audio_converter_settings
from src.services.audio_converter.clients.client import AudioConverterClient
from src.services.audio_converter.models import CompressedAudio
from src.services.tts.models import AudioFile
from src.utils.logger import get_logger

logger = get_logger(__name__)


class AudioConverterRealClient(AudioConverterClient):
    """Client that uses pydub and ffmpeg to compress WAV to MP3."""

    def compress(self, audio_file: AudioFile) -> CompressedAudio:
        """Compress WAV bytes to MP3 using pydub.

        Args:
            audio_file: The input WAV audio file.

        Returns:
            CompressedAudio object with MP3 bytes.

        Raises:
            ImportError: If pydub is not installed.
            RuntimeError: If conversion fails (e.g. ffmpeg missing).
        """
        if AudioSegment is None:
            raise ImportError(
                "pydub is required for AudioConverterRealClient. "
                "Install it with 'pip install pydub' and ensure ffmpeg is installed."
            )

        logger.info(
            "Compressing '%s' to MP3 (%s)...",
            audio_file.title,
            audio_converter_settings.AUDIO_CONVERTER_BITRATE,
        )

        try:
            # Load WAV bytes into pydub
            wav_io = io.BytesIO(audio_file.audio_bytes)
            audio = AudioSegment.from_wav(wav_io)

            # Export to MP3 in memory
            mp3_io = io.BytesIO()
            audio.export(
                mp3_io,
                format="mp3",
                bitrate=audio_converter_settings.AUDIO_CONVERTER_BITRATE,
            )
            mp3_bytes = mp3_io.getvalue()

            new_filename = audio_file.filename.replace(".wav", ".mp3")
            if new_filename == audio_file.filename:
                new_filename += ".mp3"

            return CompressedAudio(
                story_id=audio_file.story_id,
                title=audio_file.title,
                audio_bytes=mp3_bytes,
                filename=new_filename,
                format="mp3",
                bitrate=audio_converter_settings.AUDIO_CONVERTER_BITRATE,
            )
        except Exception as e:
            logger.error(f"Failed to compress audio for '{audio_file.title}': {e}")
            raise RuntimeError(f"Audio compression failed: {e}") from e
