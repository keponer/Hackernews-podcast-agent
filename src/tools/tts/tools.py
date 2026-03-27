"""LangGraph tools for generating podcast audio.

These tools wrap the TTSClient to provide a clean interface
for the workflow agents to call via LangChain.
"""

from langchain_core.tools import tool

from src.tools.scriptwriter.models import PodcastScript, RoundupScript
from src.tools.tts.clients.client import get_client
from src.tools.tts.models import AudioFile


@tool("generate_story_audio")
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


@tool("generate_roundup_audio")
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
