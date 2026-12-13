"""Unit tests for the FastAPI web server API."""

import io
from unittest import mock

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient

from tts_server.api import app

client = TestClient(app)


def test_health_endpoint() -> None:
    """Verify that the health check endpoint returns 200 and valid JSON metadata."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "supported_speakers" in data
    assert "sample_rate" in data


@mock.patch("tts_server.api.load_gold_f0")
@mock.patch("tts_server.api.GatedAudioSynthesizer")
def test_speech_endpoint_success(
    mock_synth_class: mock.MagicMock, mock_load_gold: mock.MagicMock
) -> None:
    """Verify that a valid speech request successfully outputs a WAV audio buffer."""
    mock_load_gold.return_value = 150.0

    with client:  # triggers startup event
        # Mock GatedAudioSynthesizer instance
        mock_synth = mock.MagicMock()
        mock_synth_class.return_value = mock_synth

        # Set up mock segment synthesis results
        # 16000 Hz, 16000 samples = 1.0 second duration
        wave = np.zeros(16000, dtype=np.float32)
        mock_synth.generate_segment_with_retry.return_value = (
            [wave],
            16000,
            13.0,
            1.0,
        )

        payload = {"input": "Hello speaker\nSecond segment", "voice": "ryan"}

        response = client.post("/v1/audio/speech", json=payload)

        assert response.status_code == 200
        assert response.headers["content-type"] == "audio/wav"

        # Verify output WAV buffer is correctly readable and has valid duration
        # 2 segments (1.0s each) + 2 pauses (700ms each) = 3.4 seconds total audio
        # 3.4s * 16000 samples/s = 54400 samples
        audio_data, sr = sf.read(io.BytesIO(response.content))
        assert sr == 16000
        assert len(audio_data) == 54400


@mock.patch("tts_server.api.GatedAudioSynthesizer")
def test_speech_endpoint_error_handling(
    mock_synth_class: mock.MagicMock,
) -> None:
    """Verify that model generation errors correctly result in HTTP 500 error code."""
    with client:
        mock_synth = mock.MagicMock()
        mock_synth_class.return_value = mock_synth
        mock_synth.generate_segment_with_retry.side_effect = RuntimeError(
            "Synthesis engine failed"
        )

        payload = {"input": "Fail me", "voice": "ryan"}

        response = client.post("/v1/audio/speech", json=payload)

        assert response.status_code == 500
        # Internal error details must not leak to clients
        assert response.json()["detail"] == "TTS generation failed"
        assert "Synthesis engine failed" not in response.json()["detail"]
