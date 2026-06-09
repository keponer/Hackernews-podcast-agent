"""Unit tests for utility serialization helpers."""

import base64

from pydantic import BaseModel, Field

from src.utils.serialization import Base64Bytes, PydanticBase64Bytes


class MockModel(BaseModel):
    """A dummy model for testing PydanticBase64Bytes lifecycle."""

    data: PydanticBase64Bytes = Field(...)


def test_base64_bytes_serialize() -> None:
    """Test Base64Bytes.serialize directly."""
    raw = b"hello world \x00\xff"
    expected = base64.b64encode(raw).decode("utf-8")
    assert Base64Bytes.serialize(raw) == expected


def test_base64_bytes_validate_pass_through_bytes() -> None:
    """Test that validating raw bytes directly returns them unchanged."""
    raw = b"hello world \x00\xff"
    assert Base64Bytes.validate(raw) == raw


def test_base64_bytes_validate_base64_string() -> None:
    """Test that validating a base64 encoded string decodes it back to bytes."""
    raw = b"hello world \x00\xff"
    b64_str = base64.b64encode(raw).decode("utf-8")
    assert Base64Bytes.validate(b64_str) == raw


def test_base64_bytes_validate_invalid_base64_string_fallback() -> None:
    """Test that validating a non-base64 string falls back to utf-8 encoding."""
    text = "hello world! 🧪"
    assert Base64Bytes.validate(text) == text.encode("utf-8")


def test_pydantic_model_json_serialization() -> None:
    """Test JSON serialization of Pydantic model with non-utf-8 bytes."""
    # Binary sequence containing non-utf-8 bytes (like WAV chunk size index 4: 0xe4)
    raw_binary = b"RIFF\xe4\x00\x00\x00WAVE"

    model = MockModel(data=raw_binary)

    # In mode="json", the bytes should be automatically base64-encoded to string.
    # Without our custom serializer, this raised a UnicodeDecodeError.
    dumped = model.model_dump(mode="json")
    assert isinstance(dumped["data"], str)
    assert dumped["data"] == base64.b64encode(raw_binary).decode("utf-8")


def test_pydantic_model_deserialization_from_json() -> None:
    """Test validating model from JSON correctly decodes base64."""
    raw_binary = b"RIFF\xe4\x00\x00\x00WAVE"
    b64_str = base64.b64encode(raw_binary).decode("utf-8")

    # Re-validate the serialized dictionary
    input_dict = {"data": b64_str}
    model = MockModel.model_validate(input_dict)

    # The field should be parsed back into the exact original bytes
    assert model.data == raw_binary
