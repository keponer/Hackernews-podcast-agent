"""Integration test for the real Audio Converter client."""

from pathlib import Path

import pytest

from src.services.audio_converter.clients.real_client import AudioConverterRealClient
from src.services.tts.models import AudioFile


@pytest.mark.integration
def test_real_client_compresses_roundup_wav() -> None:
    """Verify that the real AudioConverterClient can compress
    output/roundup.wav to mp3.
    """
    client = AudioConverterRealClient()

    wav_path = Path("output/roundup.wav")
    if not wav_path.exists():
        pytest.skip(f"Test requires {wav_path} to exist.")

    audio_bytes = wav_path.read_bytes()
    audio_file = AudioFile(
        story_id=None,
        title="Integration Test Roundup",
        audio_bytes=audio_bytes,
        filename="roundup.wav",
    )

    # Act
    try:
        compressed = client.compress(audio_file)
    except Exception as e:
        pytest.fail(f"Audio compression failed! Error: {e}")

    # Assert
    assert compressed.audio_bytes is not None
    assert len(compressed.audio_bytes) > 100, "MP3 file should have a substantial size"
    assert compressed.filename.endswith(".mp3")

    # Save to disk to manually verify output
    out_path = Path("output/test_output_roundup.mp3")
    out_path.write_bytes(compressed.audio_bytes)
