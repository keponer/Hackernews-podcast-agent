"""Configuration settings for the standalone Qwen3 TTS MLX Server."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve absolute path to the workspace root
PACKAGE_DIR = Path(__file__).parent.resolve()
WORKSPACE_ROOT = PACKAGE_DIR.parent.resolve()
DEFAULT_GOLD_PATH = WORKSPACE_ROOT / "qwen3_tts_openai_output.wav"
DEFAULT_GOLD_PATH_STR = (
    str(DEFAULT_GOLD_PATH)
    if DEFAULT_GOLD_PATH.exists()
    else "qwen3_tts_openai_output.wav"
)


class TTSServerSettings(BaseSettings):
    """Configuration settings for the standalone Qwen3 TTS MLX Server.

    All settings are prefixable with `TTS_SERVER_` in environment variables or .env.
    """

    # Server binding options
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # MLX Model settings
    MODEL_PATH: str = "/Users/alejandro/Code/LLMs/Qwen_TTS_CustomVoice_MLX"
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
