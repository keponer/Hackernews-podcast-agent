"""Service for generating podcast audio.

These functions wrap the TTSClient to provide a clean interface
for the weekly pipeline to synthesize audio.
"""

from src.services.scriptwriter.models import PodcastScript, RoundupScript
from src.services.tts.clients.client import get_client
from src.services.tts.models import AudioFile


def generate_story_audio(script: PodcastScript) -> AudioFile:
    """Convert a per-story podcast script to a WAV audio file.

    Takes the generated podcast script and converts the dialogue turns
    into realistic speech using the selected local TTS engine.

    Args:
        script: The complete script containing dialogue turns for a single story.

    Returns:
        AudioFile containing the generated raw WAV bytes and metadata.
    """
    client = get_client()
    return client.generate_audio(script, title=script.title)


def generate_roundup_audio(script: RoundupScript) -> AudioFile:
    """Convert the weekly roundup podcast script to a WAV audio file.

    Takes the full weekly roundup script and converts it into a single
    continuous podcast audio file.

    Args:
        script: The complete script sequence for the weekly roundup.

    Returns:
        AudioFile containing the generated raw WAV bytes and metadata.
    """
    client = get_client()
    return client.generate_audio(script, title="Weekly Roundup")
