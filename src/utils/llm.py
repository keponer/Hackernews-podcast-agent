"""LLM integration utilities for the HackerNews Podcast Agent."""

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI

from src.config.settings import settings


def get_local_llm(temperature: float = 0.7, **kwargs: Any) -> BaseChatModel:
    """Gets a ChatOpenAI instance connected to the local llama.cpp server.

    The llama.cpp server implements the OpenAI API spec, allowing us to use
    the standard LangChain OpenAI client just by changing the base URL.

    Args:
        temperature: Sampling temperature for the model
        **kwargs: Additional parameters to pass to ChatOpenAI

    Returns:
        BaseChatModel configured for the local endpoint
    """
    # The llama.cpp server expects an API key even if it doesn't use it
    # We set a dummy key to bypass OpenAI SDK validation
    return ChatOpenAI(
        base_url=f"{settings.LLAMA_CPP_ENDPOINT.rstrip('/')}/v1",
        api_key="sk-no-key-required",  # type: ignore[arg-type]
        model="local-model",
        temperature=temperature,
        **kwargs,
    )
