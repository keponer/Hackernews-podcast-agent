"""Unit tests for the TTS server configuration."""

import os
from unittest import mock

from tts_server.config import TTSServerSettings


def test_config_defaults() -> None:
    """Verify that default settings match expectations."""
    settings = TTSServerSettings()
    assert settings.HOST == "0.0.0.0"
    assert settings.PORT == 8000
    assert settings.MODEL_PATH == "/Users/alejandro/Code/LLMs/Qwen_TTS_CustomVoice_MLX"
    assert settings.DEFAULT_SPEAKER == "Ryan"
    assert "ryan" in settings.SUPPORTED_SPEAKERS


def test_config_env_overrides() -> None:
    """Verify that environment variables with TTS_SERVER_ prefix override defaults."""
    env_mock = {
        "TTS_SERVER_HOST": "127.0.0.1",
        "TTS_SERVER_PORT": "9000",
        "TTS_SERVER_PITCH_TOLERANCE_HZ": "15.5",
    }
    with mock.patch.dict(os.environ, env_mock):
        settings = TTSServerSettings()
        assert settings.HOST == "127.0.0.1"
        assert settings.PORT == 9000
        assert settings.PITCH_TOLERANCE_HZ == 15.5
