from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings using pydantic-settings."""

    # Local LLM (OpenAI Compatible - e.g. LM Studio, llama.cpp, vLLM)
    LOCAL_LLM_API_BASE: str = "http://localhost:1234/v1"
    LOCAL_LLM_API_KEY: str = "lm-studio"
    LOCAL_LLM_MODEL: str = "local-model"

    # Application Settings
    TOP_STORIES_COUNT: int = 10
    OUTPUT_DIR: str = "./output"
    CACHE_DB_PATH: str = "./output/cache.db"
    LOG_LEVEL: str = "INFO"
    READER_URL: str = "http://localhost:3000/"

    # Mock settings (for testing without external calls)
    MOCK_HACKERNEWS_SERVICES: bool = False
    MOCK_SCRAPER_SERVICES: bool = False

    # HN Client selection ("firebase", "algolia", or "hybrid")
    HN_CLIENT: str = "hybrid"

    # Optional — LangSmith Tracing
    LANGCHAIN_TRACING_V2: bool = False
    LANGCHAIN_API_KEY: str | None = None
    LANGCHAIN_PROJECT: str = "hackernews-podcast-agent"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


# Global settings instance
settings = Settings()
