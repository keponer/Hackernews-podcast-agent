"""Unit tests for the audio compression step of the pipeline."""

from unittest.mock import Mock

from src.pipeline.compression_step import compress_audio_files
from src.services.audio_converter.models import CompressedAudio
from src.services.tts.models import AudioFile


def test_compress_audio_files_success(mocker: Mock) -> None:
    # Setup test data
    wav1 = AudioFile(title="Story 1", audio_bytes=b"wav1", filename="story-1.wav")
    wav2 = AudioFile(title="Story 2", audio_bytes=b"wav2", filename="story-2.wav")
    audio_files = [wav1, wav2]

    compressed1 = CompressedAudio(
        title="Story 1", audio_bytes=b"mp3-1", filename="story-1.mp3", bitrate="192k"
    )
    compressed2 = CompressedAudio(
        title="Story 2", audio_bytes=b"mp3-2", filename="story-2.mp3", bitrate="192k"
    )

    # Mocks
    mock_compress = mocker.patch("src.pipeline.compression_step.compress_audio")
    mock_compress.side_effect = [compressed1, compressed2]

    # Execution
    result = compress_audio_files(audio_files)

    # Verification
    assert len(result) == 2
    assert result[0] == compressed1
    assert result[1] == compressed2
    assert mock_compress.call_count == 2


def test_compress_audio_files_partial_failure(mocker: Mock) -> None:
    # Setup test data
    wav1 = AudioFile(title="Story 1", audio_bytes=b"wav1", filename="story-1.wav")
    wav2 = AudioFile(title="Story 2", audio_bytes=b"wav2", filename="story-2.wav")
    audio_files = [wav1, wav2]

    compressed2 = CompressedAudio(
        title="Story 2", audio_bytes=b"mp3-2", filename="story-2.mp3", bitrate="192k"
    )

    # Mocks
    mock_compress = mocker.patch("src.pipeline.compression_step.compress_audio")
    mock_compress.side_effect = [Exception("Compression failed"), compressed2]

    # Execution
    result = compress_audio_files(audio_files)

    # Verification
    assert len(result) == 1
    assert result[0] == compressed2
    assert mock_compress.call_count == 2


def test_compress_audio_files_empty_list(mocker: Mock) -> None:
    # Execution
    result = compress_audio_files([])

    # Verification
    assert result == []
