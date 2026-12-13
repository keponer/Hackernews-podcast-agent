"""Configuration settings for the standalone Qwen3 TTS MLX Server."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# The bundled gold-reference waveform ships with the server package.
PACKAGE_DIR = Path(__file__).parent.resolve()
DEFAULT_GOLD_PATH = PACKAGE_DIR / "assets" / "gold_reference.wav"
DEFAULT_GOLD_PATH_STR = (
    str(DEFAULT_GOLD_PATH)
    if DEFAULT_GOLD_PATH.exists()
    else "assets/gold_reference.wav"
)


class TTSServerSettings(BaseSettings):
    """Configuration settings for the standalone Qwen3 TTS MLX Server.

    All settings are prefixable with `TTS_SERVER_` in environment variables or .env.
    """

    # Server binding options. This server has no authentication: bind to
    # loopback by default and never expose it to an untrusted network.
    HOST: str = "127.0.0.1"
    PORT: int = 8000

    # MLX Model settings. Point TTS_SERVER_MODEL_PATH at your local copy of
    # the Qwen3-TTS CustomVoice MLX weights (see README.md).
    MODEL_PATH: str = "./models/Qwen_TTS_CustomVoice_MLX"
    MAX_NEW_TOKENS: int = 4096

    # Generation defaults
    DEFAULT_SPEAKER: str = "Ryan"
    DEFAULT_LANGUAGE: str = "en"
    DEFAULT_INSTRUCTIONS: str = (
        "Ignore the tone of the text. Deliver this as a knowledgeable tech "
        "enthusiast. Speak with a professional yet conversational tone, ensuring "
        "high clarity and sharp articulation of technical terms. Maintain a "
        "steady, forward-moving pace with natural pauses for emphasis. Avoid "
        "dramatic emotional shifts, don't whisper, don't emulate a "
        "dream, keep constant and natural; "
        "keep the energy focused, intelligent, and "
        "authoritative."
    )
    DEFAULT_TEMPERATURE: float = 0.7
    DEFAULT_TOP_P: float = 0.9
    DEFAULT_REPETITION_PENALTY: float = 1.05

    # Gating & quality control settings
    GOLD_REFERENCE_PATH: str = DEFAULT_GOLD_PATH_STR
    PITCH_TOLERANCE_HZ: float = 10.0
    SPEED_THRESHOLD: float = 13.0
    MAX_RETRIES: int = 20

    # Speakers natively supported by the CustomVoice model
    SUPPORTED_SPEAKERS: set[str] = {
        "ryan",
        "aiden",
        "vivian",
        "serena",
        "uncle_fu",
        "dylan",
        "eric",
        "ono_anna",
        "sohee",
    }

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="TTS_SERVER_",
        extra="ignore",
    )


# Instantiate settings singleton
settings = TTSServerSettings()
