"""Utility serialization helpers for pipeline data structures."""

import base64
from typing import Annotated, Any, cast

from pydantic import BeforeValidator, PlainSerializer


class Base64Bytes:
    """Utility class to handle binary data serialization and validation in Pydantic.

    WHY WE NEED THIS:
    In Pydantic v2, when serializing a model using `.model_dump(mode="json")`,
    Pydantic automatically attempts to decode all `bytes` fields to UTF-8 strings.
    For raw binary data (such as WAV or MP3 audio bytes), this raises a
    UnicodeDecodeError (e.g., 'utf-8' codec can't decode byte 0xe4 in position 4)
    because binary audio headers and streams contain arbitrary byte patterns
    that are not valid UTF-8 sequences.

    This utility provides a custom type helper that:
    1. Encodes binary bytes into a safe Base64 string for JSON serialization.
    2. Validates and decodes Base64 strings back to the original bytes when loading.
    """

    @staticmethod
    def validate(v: Any) -> bytes:
        """Decode a base64 encoded string to bytes, or pass-through raw bytes.

        If the value is a string, it attempts to base64-decode it.
        If base64 decoding fails, it falls back to standard UTF-8 string encoding.
        If the value is already bytes, it returns them directly.
        """
        if isinstance(v, str):
            try:
                return base64.b64decode(v)
            except Exception:
                return v.encode("utf-8")
        return cast(bytes, v)

    @staticmethod
    def serialize(b: bytes) -> str:
        """Encode bytes to a base64 string for JSON representation."""
        return base64.b64encode(b).decode("utf-8")


# Pydantic type annotation to be used in models to automatically handle base64 lifecycle
PydanticBase64Bytes = Annotated[
    bytes,
    BeforeValidator(Base64Bytes.validate),
    PlainSerializer(Base64Bytes.serialize, return_type=str, when_used="json"),
]
