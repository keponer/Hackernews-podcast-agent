"""TTS (Text-to-Speech) service package.

Exports the models and service functions for the application.
"""

from src.services.tts.models import AudioFile

from .service import generate_roundup_audio, generate_story_audio

__all__ = [
    "AudioFile",
    "generate_story_audio",
    "generate_roundup_audio",
]
