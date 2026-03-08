import os

import pytest
from langchain_core.messages import HumanMessage

from src.config.settings import settings
from src.utils.llm import get_local_llm


@pytest.mark.skipif(
    not os.getenv("RUN_REAL_LLM_TESTS"),
    reason="Requires live local LLM server. Set RUN_REAL_LLM_TESTS=1.",
)
def test_local_llm_connection() -> None:
    """Integration test to verify connectivity with the local llama.cpp server.

    This test hits the actual configured LLAMA_CPP_ENDPOINT and verifies the
    model can generate a response to a simple prompt.
    """
    assert settings.LLAMA_CPP_ENDPOINT, "LLAMA_CPP_ENDPOINT must be configured"

    # Initialize the LLM client
    llm = get_local_llm(temperature=0.7)

    # Create an simple prompt
    messages = [
        HumanMessage(
            content="Can you confirm you're receiving this message? Simply reply 'YES'."
        )
    ]

    # Invoke the model
    response = llm.invoke(messages)

    # Assertions
    assert response is not None
    assert isinstance(response.content, str)
    assert len(response.content) > 0
