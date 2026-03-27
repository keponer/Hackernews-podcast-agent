"""TTS (Text-to-Speech) tool package.

Exports the models and LangGraph tools for the application.
"""

from src.tools.tts.models import AudioFile
from src.tools.tts.tools import generate_roundup_audio, generate_story_audio

__all__ = [
    "AudioFile",
    "generate_story_audio",
    "generate_roundup_audio",
]
