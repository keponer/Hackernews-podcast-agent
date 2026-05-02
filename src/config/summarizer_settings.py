"""Settings for the Summarizer service.

All values are configurable via environment variables or the .env file.
Override these to tune the length and depth of podcast-ready summaries
without any code changes.

Usage:
    from src.config.summarizer_settings import summarizer_settings
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class SummarizerSettings(BaseSettings):
    """Summarizer-specific configuration.

    Controls the sizing of article and comment summaries so they produce
    podcast segments of the desired length (~5–10 minutes per story).
    """

    # Mock toggle
    MOCK_SUMMARIZER_SERVICES: bool = False

    # Output token cap — prevents unbounded generation from the local LLM.
    # At ~1.3 tokens/word, 2048 tokens covers ~1500 words, well above the
    # largest expected summary (200 words narrative + 5 insights + 3 perspectives
    # + structured JSON overhead). 1024 was too tight for comments structured output.
    SUMMARY_MAX_TOKENS: int = 16384

    # Input token cap — prevents exceeding the LLM context window.
    # Typically 8k for local models like Qwen 2.5. 6000 is a safe ceiling.
    SUMMARY_MAX_INPUT_TOKENS: int = 16384

    # Strategy used to reduce text if input exceeds SUMMARY_MAX_INPUT_TOKENS.
    # Supported: "truncate" (future: "map_reduce", "chunk").
    SUMMARY_REDUCTION_STRATEGY: str = "truncate"

    # Article summary dimensions
    SUMMARY_ARTICLE_MIN_WORDS: int = 500
    SUMMARY_ARTICLE_MAX_WORDS: int = 800
    SUMMARY_ARTICLE_MIN_KEY_POINTS: int = 3
    SUMMARY_ARTICLE_MAX_KEY_POINTS: int = 5

    # Comments summary dimensions
    SUMMARY_COMMENTS_MIN_WORDS: int = 300
    SUMMARY_COMMENTS_MAX_WORDS: int = 500
    SUMMARY_COMMENTS_MIN_INSIGHTS: int = 3
    SUMMARY_COMMENTS_MAX_INSIGHTS: int = 5
    SUMMARY_COMMENTS_MIN_PERSPECTIVES: int = 2
    SUMMARY_COMMENTS_MAX_PERSPECTIVES: int = 3

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


# Global settings instance
summarizer_settings = SummarizerSettings()
