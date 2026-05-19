"""Unit tests for the Qwen3 TTS MLX model engine wrapper."""

from unittest import mock
import numpy as np
import pytest

from tts_server.engine import Qwen3TTSEngine


def test_speaker_mapping():
    """Verify that voice parameters map correctly to canonical speaker names."""
    engine = Qwen3TTSEngine()
    # Test valid mappings
    assert engine.get_canonical_speaker("ryan") == "Ryan"
    assert engine.get_canonical_speaker("Aiden") == "Aiden"
    assert engine.get_canonical_speaker("Serena") == "Serena"
    assert engine.get_canonical_speaker("uncle-fu") == "Uncle_Fu"
    assert engine.get_canonical_speaker("ono-anna") == "Ono_Anna"

    # Test invalid / fallback mapping
    assert engine.get_canonical_speaker("nonexistent") == "Ryan"


def test_engine_load_error_when_mlx_missing():
    """Verify that load() raises RuntimeError when MLX dependencies are not installed."""
    with mock.patch("tts_server.engine.MLX_AVAILABLE", False):
        engine = Qwen3TTSEngine()
        with pytest.raises(RuntimeError, match="mlx-audio and mlx are not installed"):
            engine.load()


def test_engine_generate_segment():
    """Verify segment generation parameters and outputs with mocked MLX."""
    # Setup mocks
    mock_model = mock.MagicMock()
    mock_model.sample_rate = 16000

    mock_result1 = mock.MagicMock()
    mock_result1.audio = np.array([0.1, 0.2], dtype=np.float32)
    mock_result1.sample_rate = 16000

    mock_result2 = mock.MagicMock()
    mock_result2.audio = np.array([0.3, 0.4], dtype=np.float32)
    mock_result2.sample_rate = 16000

    mock_model.generate.return_value = [mock_result1, mock_result2]

    mock_load_model = mock.MagicMock(return_value=mock_model)
    mock_mx = mock.MagicMock()

    with mock.patch("tts_server.engine.MLX_AVAILABLE", True), mock.patch(
        "tts_server.engine.load_model", mock_load_model
    ), mock.patch("tts_server.engine.mx", mock_mx):
        engine = Qwen3TTSEngine(model_path="/fake/model/path")
        wavs, sr = engine.generate_segment(
            text="Hello test",
            voice="ryan",
            temperature=0.8,
            top_p=0.95,
        )

        # Assertions
        mock_load_model.assert_called_once_with("/fake/model/path", strict=False)
        mock_mx.random.seed.assert_called_once_with(42)

        # Check call arguments of generate
        mock_model.generate.assert_called_once()
        gen_kwargs = mock_model.generate.call_args[1]
        assert gen_kwargs["text"] == "Hello test"
        assert gen_kwargs["voice"] == "Ryan"
        assert gen_kwargs["temperature"] == 0.8
        assert gen_kwargs["top_p"] == 0.95

        assert sr == 16000
        assert len(wavs) == 2
        assert np.array_equal(wavs[0], np.array([0.1, 0.2], dtype=np.float32))
        assert np.array_equal(wavs[1], np.array([0.3, 0.4], dtype=np.float32))
