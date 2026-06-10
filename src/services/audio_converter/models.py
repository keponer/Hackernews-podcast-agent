"""Domain models for the Audio Converter service."""

from pydantic import BaseModel, Field

from src.utils.serialization import PydanticBase64Bytes


class CompressedAudio(BaseModel):
    """Represents a compressed audio file.

    Usually an MP3 version of a previously generated WAV file.
    """

    story_id: int | None = Field(
        default=None,
        description="HN item ID covered by this episode. None for the weekly roundup.",
    )
    title: str = Field(description="Human-readable title of the episode.")
    audio_bytes: PydanticBase64Bytes = Field(
        description="Compressed audio content (e.g. MP3 bytes)."
    )
    filename: str = Field(description="Output filename with compression extension.")
    format: str = Field(default="mp3", description="Audio format (e.g. 'mp3').")
    bitrate: str = Field(description="Bitrate used for compression.")
