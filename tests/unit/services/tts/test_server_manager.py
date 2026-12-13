"""Unit tests for the TTS server lifecycle manager."""

from typing import Any
from unittest.mock import Mock, mock_open, patch

import pytest

from src.config.tts_settings import tts_settings
from src.services.tts.server_manager import is_server_healthy, manage_tts_server


def test_is_server_healthy_success(mocker: Mock) -> None:
    """Test is_server_healthy returns True when the server returns status: ok."""
    mock_get = mocker.patch("requests.get")
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"status": "ok"}
    mock_get.return_value = mock_response

    assert is_server_healthy("http://localhost:8000/health") is True
    mock_get.assert_called_once_with("http://localhost:8000/health", timeout=2.0)


def test_is_server_healthy_bad_status(mocker: Mock) -> None:
    """Test is_server_healthy returns False when the server returns non-ok status."""
    mock_get = mocker.patch("requests.get")
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"status": "error"}
    mock_get.return_value = mock_response

    assert is_server_healthy("http://localhost:8000/health") is False


def test_is_server_healthy_http_error(mocker: Mock) -> None:
    """Test is_server_healthy returns False when connection raises an exception."""
    mock_get = mocker.patch("requests.get")
    mock_get.side_effect = Exception("Connection refused")

    assert is_server_healthy("http://localhost:8000/health") is False


@patch.object(tts_settings, "MOCK_TTS_SERVICES", True)
def test_manage_tts_server_mocked_active(mocker: Mock) -> None:
    """Test manage_tts_server is a no-op when MOCK_TTS_SERVICES is True."""
    mock_get = mocker.patch("requests.get")
    mock_popen = mocker.patch("subprocess.Popen")

    with manage_tts_server():
        pass

    mock_get.assert_not_called()
    mock_popen.assert_not_called()


@patch.object(tts_settings, "MOCK_TTS_SERVICES", False)
@patch.object(tts_settings, "TTS_ENDPOINT", "http://localhost:8000/v1")
def test_manage_tts_server_already_running(mocker: Mock) -> None:
    """Test manage_tts_server yields immediately if server is already running."""
    mock_get = mocker.patch("requests.get")
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"status": "ok"}
    mock_get.return_value = mock_response

    mock_popen = mocker.patch("subprocess.Popen")

    with manage_tts_server():
        pass

    mock_get.assert_called_once_with("http://localhost:8000/health", timeout=2.0)
    mock_popen.assert_not_called()


@patch.object(tts_settings, "MOCK_TTS_SERVICES", False)
@patch.object(tts_settings, "TTS_ENDPOINT", "http://localhost:8000/v1")
def test_manage_tts_server_offline_success(mocker: Mock) -> None:
    """Test manage_tts_server spawns server if offline and shuts it down on exit."""
    # 1. First health check: offline (raises error)
    # 2. Subsequent health check: online (returns ok)
    mock_get = mocker.patch("requests.get")
    mock_response_ok = Mock()
    mock_response_ok.status_code = 200
    mock_response_ok.json.return_value = {"status": "ok"}
    mock_get.side_effect = [
        Exception("Offline"),  # Initial check
        mock_response_ok,  # Check in wait loop
    ]

    # Mock open for log file
    mocker.patch("pathlib.Path.open", mock_open())

    # Mock subprocess
    mock_process = Mock()
    mock_process.pid = 12345
    mock_process.poll.return_value = None  # Process is running
    mock_process.stdout.readline.return_value = ""
    mock_popen = mocker.patch("subprocess.Popen", return_value=mock_process)

    with manage_tts_server():
        pass

    # Verify subprocess spawning
    mock_popen.assert_called_once()
    assert "tts_server.main" in mock_popen.call_args[0][0]

    # Verify process termination
    mock_process.terminate.assert_called_once()
    mock_process.wait.assert_called_once_with(timeout=10.0)


@patch.object(tts_settings, "MOCK_TTS_SERVICES", False)
@patch.object(tts_settings, "TTS_ENDPOINT", "http://localhost:8000/v1")
def test_manage_tts_server_offline_start_failure(mocker: Mock) -> None:
    """Test manage_tts_server raises RuntimeError if spawned process exits early."""
    # Health checks always fail
    mock_get = mocker.patch("requests.get")
    mock_get.side_effect = Exception("Offline")

    # Mock open for log file
    mocker.patch("pathlib.Path.open", mock_open())

    # Mock subprocess that terminates immediately
    mock_process = Mock()
    mock_process.pid = 12345
    mock_process.poll.return_value = 1  # Exit code 1
    mock_process.returncode = 1
    mock_process.stdout.readline.return_value = ""
    mocker.patch("subprocess.Popen", return_value=mock_process)

    # We mock time.sleep to run quickly
    mocker.patch("time.sleep")

    with (
        pytest.raises(RuntimeError, match="TTS server failed to start"),
        manage_tts_server(),
    ):
        pass

    # Clean up does not terminate the process if it has already exited
    mock_process.terminate.assert_not_called()


@patch.object(tts_settings, "MOCK_TTS_SERVICES", False)
@patch.object(tts_settings, "TTS_ENDPOINT", "http://localhost:8000/v1")
def test_manage_tts_server_uses_pipeline_timestamp(mocker: Mock) -> None:
    """Test manage_tts_server uses timestamp from active pipeline log file."""
    mock_get = mocker.patch("requests.get")
    mock_response_ok = Mock()
    mock_response_ok.status_code = 200
    mock_response_ok.json.return_value = {"status": "ok"}
    mock_get.side_effect = [
        Exception("Offline"),
        mock_response_ok,
    ]

    opened_paths = []
    mock_open_func = mock_open()

    def mock_open_wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
        opened_paths.append(self)
        return mock_open_func(*args, **kwargs)

    mocker.patch("pathlib.Path.open", mock_open_wrapper)

    mocker.patch(
        "src.services.tts.server_manager.get_active_log_file_path",
        return_value="/some/path/pipeline_20260524_165916.log",
    )

    mock_process = Mock()
    mock_process.pid = 12345
    mock_process.poll.return_value = None
    mock_process.stdout.readline.return_value = ""
    mocker.patch("subprocess.Popen", return_value=mock_process)

    with manage_tts_server():
        pass

    # Verify that the log file was opened with the correct timestamped filename
    assert len(opened_paths) == 1
    assert opened_paths[0].name == "tts_server_20260524_165916.log"


@patch.object(tts_settings, "MOCK_TTS_SERVICES", False)
@patch.object(tts_settings, "TTS_ENDPOINT", "http://localhost:8000/v1")
def test_manage_tts_server_fallback_timestamp(mocker: Mock) -> None:
    """Test manage_tts_server falls back to current time if pipeline log not active."""
    mock_get = mocker.patch("requests.get")
    mock_response_ok = Mock()
    mock_response_ok.status_code = 200
    mock_response_ok.json.return_value = {"status": "ok"}
    mock_get.side_effect = [
        Exception("Offline"),
        mock_response_ok,
    ]

    opened_paths = []
    mock_open_func = mock_open()

    def mock_open_wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
        opened_paths.append(self)
        return mock_open_func(*args, **kwargs)

    mocker.patch("pathlib.Path.open", mock_open_wrapper)

    mocker.patch(
        "src.services.tts.server_manager.get_active_log_file_path",
        return_value=None,
    )

    mock_datetime = mocker.patch("src.services.tts.server_manager.datetime")
    mock_now = Mock()
    mock_now.strftime.return_value = "20260524_180000"
    mock_datetime.datetime.now.return_value = mock_now

    mock_process = Mock()
    mock_process.pid = 12345
    mock_process.poll.return_value = None
    mock_process.stdout.readline.return_value = ""
    mocker.patch("subprocess.Popen", return_value=mock_process)

    with manage_tts_server():
        pass

    assert len(opened_paths) == 1
    assert opened_paths[0].name == "tts_server_20260524_180000.log"
