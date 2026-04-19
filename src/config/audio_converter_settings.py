"""Audio Converter-specific configuration settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class AudioConverterSettings(BaseSettings):
    """Settings for the Audio Converter service.

    Determines how WAV files are compressed to MP3.

    Environment variables:
        AUDIO_CONVERTER_BITRATE         MP3 bitrate (e.g., "192k", "128k").
        MOCK_AUDIO_CONVERTER_SERVICES   Set to true to use the mock client.
    """

    # MP3 encoding bitrate
    AUDIO_CONVERTER_BITRATE: str = "192k"

    # Mock toggle
    MOCK_AUDIO_CONVERTER_SERVICES: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


# Global audio converter settings instance
audio_converter_settings = AudioConverterSettings()
