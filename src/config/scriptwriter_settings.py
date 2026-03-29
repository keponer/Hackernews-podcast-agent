"""Settings for the Script Writer tool.

All values are configurable via environment variables or the .env file.
Override these to tune the length and depth of podcast scripts without
any code changes.

Usage:
    from src.config.scriptwriter_settings import scriptwriter_settings
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class ScriptWriterSettings(BaseSettings):
    """Script Writer-specific configuration.

    Controls the generation of conversational podcast scripts, ensuring
    they fit desired length constraints.
    """

    # Mock toggle
    MOCK_SCRIPTWRITER_TOOLS: bool = False

    # Output token cap — bounded to prevent unbounded local LLM generation.
    SCRIPTWRITER_MAX_TOKENS: int = 4096

    # Constraints for single-story scripts
    STORY_SCRIPT_MIN_TURNS: int = 10
    STORY_SCRIPT_MAX_TURNS: int = 30
    STORY_SCRIPT_MIN_WORDS: int = 1000
    STORY_SCRIPT_MAX_WORDS: int = 1500

    # Constraints for weekly roundup scripts
    ROUNDUP_SCRIPT_MIN_TURNS: int = 10
    ROUNDUP_SCRIPT_MAX_TURNS: int = 100
    ROUNDUP_SCRIPT_MIN_WORDS: int = 3500
    ROUNDUP_SCRIPT_MAX_WORDS: int = 5000

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


# Global settings instance
scriptwriter_settings = ScriptWriterSettings()
