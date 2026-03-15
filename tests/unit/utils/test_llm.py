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
    assert str(llm.openai_api_base) == settings.LOCAL_LLM_API_BASE
    assert llm.temperature == 0.7
    key = llm.openai_api_key
    assert isinstance(key, SecretStr)
    assert key.get_secret_value() == settings.LOCAL_LLM_API_KEY


def test_get_local_llm_custom_params() -> None:
    """Test getting local LLM with custom parameters overrides."""
    llm = get_local_llm(temperature=0.2, max_tokens=100)

    assert isinstance(llm, ChatOpenAI)
    assert llm.temperature == 0.2
    assert llm.max_tokens == 100


@patch("src.utils.llm.settings")
def test_get_local_llm_settings_integration(mock_settings: MagicMock) -> None:
    """Test that it properly reads from settings."""
    mock_settings.LOCAL_LLM_API_BASE = "http://testserver:1234/v1"
    mock_settings.LOCAL_LLM_API_KEY = "test-key"
    mock_settings.LOCAL_LLM_MODEL = "test-model"

    llm = cast(ChatOpenAI, get_local_llm())
    assert str(llm.openai_api_base) == "http://testserver:1234/v1"

    key = llm.openai_api_key
    assert isinstance(key, SecretStr)
    assert key.get_secret_value() == "test-key"
    assert llm.model_name == "test-model"
