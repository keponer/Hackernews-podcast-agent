"""Audio Converter clients package."""

from src.services.audio_converter.clients.client import (
    AudioConverterClient,
    get_client,
)

__all__ = ["AudioConverterClient", "get_client"]
