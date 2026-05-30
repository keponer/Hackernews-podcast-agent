from pydantic_settings import BaseSettings, SettingsConfigDict


class TelegramSettings(BaseSettings):
    """Telegram configuration for automated podcast delivery."""

    ENABLE_TELEGRAM_DELIVERY: bool = False
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHANNEL_ID: str = ""
    TELEGRAM_RETRY_ATTEMPTS: int = 3
    TELEGRAM_RETRY_DELAY: float = 5.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


# Global telegram settings instance
telegram_settings = TelegramSettings()
