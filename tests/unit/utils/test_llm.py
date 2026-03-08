from typing import cast
from unittest.mock import MagicMock, patch

from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from src.config.settings import settings
from src.utils.llm import get_local_llm


def test_get_local_llm_default_params() -> None:
    """Test getting local LLM with default parameters."""
    llm = get_local_llm()

    assert isinstance(llm, ChatOpenAI)
    # The pydantic model for ChatOpenAI makes base_url accessible
    assert str(llm.openai_api_base) == f"{settings.LLAMA_CPP_ENDPOINT.rstrip('/')}/v1"
    assert llm.temperature == 0.7
    key = llm.openai_api_key
    assert isinstance(key, SecretStr)
    assert key.get_secret_value() == "sk-no-key-required"


def test_get_local_llm_custom_params() -> None:
    """Test getting local LLM with custom parameters overrides."""
    llm = get_local_llm(temperature=0.2, max_tokens=100)

    assert isinstance(llm, ChatOpenAI)
    assert llm.temperature == 0.2
    assert llm.max_tokens == 100


@patch("src.utils.llm.settings")
def test_get_local_llm_settings_integration(mock_settings: MagicMock) -> None:
    """Test that it properly reads from settings."""
    mock_settings.LLAMA_CPP_ENDPOINT = "http://testserver:1234/"

    llm = cast(ChatOpenAI, get_local_llm())
    assert str(llm.openai_api_base) == "http://testserver:1234/v1"
