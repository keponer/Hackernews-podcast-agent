"""Settings for the Script Writer service.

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
    MOCK_SCRIPTWRITER_SERVICES: bool = False

    # Output token cap — bounded to prevent unbounded local LLM generation.
    SCRIPTWRITER_MAX_TOKENS: int = 24576

    # Constraints for single-story scripts
    STORY_SCRIPT_MIN_TURNS: int = 8
    STORY_SCRIPT_MAX_TURNS: int = 20
    STORY_SCRIPT_MIN_WORDS: int = 750
    STORY_SCRIPT_MAX_WORDS: int = 1400

    # Constraints for weekly roundup scripts
    ROUNDUP_SCRIPT_MIN_TURNS: int = 50
    ROUNDUP_SCRIPT_MAX_TURNS: int = 85
    ROUNDUP_SCRIPT_MIN_WORDS: int = 2100
    ROUNDUP_SCRIPT_MAX_WORDS: int = 2800
    ROUNDUP_SCRIPT_OPENER_WORDS: int = 200
    ROUNDUP_SCRIPT_STORY_PREVIEW_MIN_WORDS: int = 220
    ROUNDUP_SCRIPT_STORY_PREVIEW_MAX_WORDS: int = 260
    ROUNDUP_SCRIPT_FINAL_HOOK_WORDS: int = 100

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


# Global settings instance
scriptwriter_settings = ScriptWriterSettings()
