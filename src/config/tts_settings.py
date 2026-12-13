"""TTS-specific configuration settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class TTSSettings(BaseSettings):
    """Settings for the Text-to-Speech service.

    These are kept in a dedicated file (rather than the core settings.py) so
    TTS tuning parameters don't pollute the shared application config — the
    same pattern used by summarizer_settings.py and scriptwriter_settings.py.

    Environment variables (all optional, have sensible defaults):
        TTS_ENDPOINT        Base URL of the local OpenAI-compatible TTS server
                            (see tts_server/README.md in this repository).
        TTS_MODEL           Model name to send in the API request body.
        TTS_VOICE           Voice/speaker identifier understood by the server
                            (e.g. "ryan" for the bundled Qwen3-TTS server).
        TTS_SPEED           Playback speed multiplier (1.0 = normal).
        MOCK_TTS_SERVICES   Set to true to use the mock client (no server needed).
    """

    # Endpoint for the local OpenAI-compatible TTS server (tts_server/)
    TTS_ENDPOINT: str = "http://localhost:8000/v1"

    # Model identifier forwarded in the API request (server ignores it, but required)
    TTS_MODEL: str = "tts-1"

    # Speaker voice — must be a speaker supported by the TTS server
    TTS_VOICE: str = "ryan"

    # Speed multiplier (1.0 = normal)
    TTS_SPEED: float = 1.0

    # Mock toggle — set true to bypass the live server during tests/dev
    MOCK_TTS_SERVICES: bool = False

    # Timeout for the TTS API request (in seconds)
    # Generation can be very slow for long scripts, so a generous timeout is needed.
    TTS_TIMEOUT: float = 3600.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


# Global TTS settings instance
tts_settings = TTSSettings()
