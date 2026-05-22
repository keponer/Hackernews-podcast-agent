"""Integration tests for the TTS server lifecycle manager."""

import os
from urllib.parse import urlparse

import pytest
import requests

from src.config.tts_settings import tts_settings
from src.services.tts.server_manager import is_server_healthy, manage_tts_server

_RUN_INTEGRATION_TESTS = (
    os.getenv("RUN_LLM_INTEGRATION_TESTS", "false").lower() == "true"
)
_SKIP_REASON = (
    "Real server manager integration tests are disabled. "
    "Set RUN_LLM_INTEGRATION_TESTS=true to enable them."
)


@pytest.mark.integration
@pytest.mark.skipif(not _RUN_INTEGRATION_TESTS, reason=_SKIP_REASON)
def test_manage_tts_server_integration() -> None:
    """Verify that we can start the real server process, query its health, and shut it down."""
    # Temporarily force real TTS services mode for integration test
    original_mock = tts_settings.MOCK_TTS_SERVICES
    tts_settings.MOCK_TTS_SERVICES = False

    try:
        endpoint = tts_settings.TTS_ENDPOINT
        if "/v1" in endpoint:
            health_url = endpoint.replace("/v1", "/health")
        else:
            health_url = endpoint.rstrip("/") + "/health"

        # Verify server starts, responds, and terminates cleanly
        with manage_tts_server():
            # Server should be healthy inside context
            assert is_server_healthy(health_url) is True

            # Perform direct HTTP GET request to check response body
            response = requests.get(health_url, timeout=5.0)
            assert response.status_code == 200
            data = response.json()
            assert data.get("status") == "ok"
            assert "supported_speakers" in data

        # Outside the context, the server must be stopped/offline
        assert is_server_healthy(health_url) is False

    finally:
        # Restore mock settings
        tts_settings.MOCK_TTS_SERVICES = original_mock
