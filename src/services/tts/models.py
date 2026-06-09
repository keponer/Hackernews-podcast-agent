"""Domain models for the TTS (Text-to-Speech) tool."""

from pydantic import BaseModel, Field

from src.utils.serialization import PydanticBase64Bytes


class AudioFile(BaseModel):
    """Represents a generated audio file for a single podcast episode.

    Carries the raw WAV bytes together with the contextual metadata needed
    by the pipeline agent to write the file to the output directory.
    """

    story_id: int | None = Field(
        default=None,
        description="HN item ID covered by this episode. None for the weekly roundup.",
    )
    title: str = Field(
        description="Human-readable title of the episode (used to build the filename)."
    )
    audio_bytes: PydanticBase64Bytes = Field(
        description="Raw WAV audio content returned by the TTS server."
    )
    filename: str = Field(
        description="Suggested output filename, e.g. '001-some-title.wav'."
    )
