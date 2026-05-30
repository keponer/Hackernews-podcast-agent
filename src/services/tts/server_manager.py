"""Lifecycle management for the local Text-to-Speech (TTS) server."""

import contextlib
import datetime
import os
import re
import subprocess
import sys
import threading
import time
from collections.abc import Generator
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests

from src.config.tts_settings import tts_settings
from src.utils.logger import get_active_log_file_path, get_logger

logger = get_logger(__name__)


def is_server_healthy(health_url: str) -> bool:
    """Check if the TTS server health endpoint returns a successful status.

    Args:
        health_url: The URL to the health check endpoint.

    Returns:
        True if the server is healthy and responding, False otherwise.
    """
    try:
        response = requests.get(health_url, timeout=2.0)
        if response.status_code == 200:
            data = response.json()
            return bool(data.get("status") == "ok")
    except Exception:
        pass
    return False


def _forward_logs(proc_stdout: Any, file_handle: Any) -> None:
    """Read logs from uvicorn subprocess and write to both file and console."""
    try:
        for line in iter(proc_stdout.readline, ""):
            if file_handle is not None:
                file_handle.write(line)
                file_handle.flush()
            sys.stdout.write(line)
            sys.stdout.flush()
    except Exception:
        pass
    finally:
        with contextlib.suppress(Exception):
            proc_stdout.close()


@contextlib.contextmanager
def manage_tts_server() -> Generator[None, None, None]:
    """Context manager to ensure the local TTS server is running and healthy.

    If MOCK_TTS_SERVICES is enabled, this is a no-op.
    Otherwise, it checks the configured health endpoint. If offline, it spawns
    the server as a background subprocess, waits for it to report healthy,
    and terminates it upon exiting the context.
    """
    if tts_settings.MOCK_TTS_SERVICES:
        logger.info("Mock TTS services active. Skipping server lifecycle management.")
        yield
        return

    # Parse endpoint and construct health check URL
    endpoint = tts_settings.TTS_ENDPOINT
    if "/v1" in endpoint:
        health_url = endpoint.replace("/v1", "/health")
    else:
        health_url = endpoint.rstrip("/") + "/health"

    # 1. Check if server is already running
    logger.info("Checking if TTS server is already running at %s...", health_url)
    if is_server_healthy(health_url):
        logger.info("TTS server is already running and healthy.")
        yield
        return

    logger.info("TTS server is offline. Preparing to spawn a new instance...")

    # 2. Spawn the standalone TTS server
    parsed = urlparse(endpoint)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 8000

    # Locate project root (three levels up from src/services/tts/server_manager.py)
    project_root = Path(__file__).resolve().parents[3]
    cmd = [
        sys.executable,
        "-m",
        "tts_server.main",
        "serve",
        "--host",
        host,
        "--port",
        str(port),
    ]

    logger.info("Spawning standalone TTS server: %s", " ".join(cmd))

    # Redirect stdout/stderr to a log file for troubleshooting
    active_log = get_active_log_file_path()
    timestamp = None
    if active_log:
        match = re.search(r"pipeline_(\d{8}_\d{6})\.log", active_log)
        if match:
            timestamp = match.group(1)

    if not timestamp:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    log_file_path = project_root / f"tts_server_{timestamp}.log"
    log_file: Any = None
    try:
        # We manually close log_file after Popen, so we cannot use 'with' context
        log_file = log_file_path.open("w", encoding="utf-8")  # noqa: SIM115
    except Exception as e:
        logger.warning(
            "Failed to open tts_server.log, server output "
            "will only print to console: %s",
            e,
        )

    process = None
    try:
        process = subprocess.Popen(
            cmd,
            cwd=str(project_root),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            env=os.environ.copy(),
        )

        # Start a background daemon thread to forward logs to both file and console
        thread = threading.Thread(
            target=_forward_logs,
            args=(process.stdout, log_file),
            daemon=True,
        )
        thread.start()

        # 3. Wait for the server to report healthy
        max_wait_seconds = 120
        wait_interval = 2.0
        start_time = time.time()
        healthy = False

        logger.info("Waiting for spawned TTS server to become healthy...")
        while time.time() - start_time < max_wait_seconds:
            # Check if process terminated early
            if process.poll() is not None:
                logger.error(
                    "TTS server process terminated unexpectedly with exit code %d",
                    process.returncode,
                )
                break

            if is_server_healthy(health_url):
                healthy = True
                logger.info("Spawned TTS server is now healthy and ready.")
                break

            time.sleep(wait_interval)

        if not healthy:
            raise RuntimeError(
                "TTS server failed to start or report healthy within timeout."
            )

        yield

    finally:
        if process is not None and process.poll() is None:
            logger.info(
                "Shutting down spawned TTS server process (PID %d)...",
                process.pid,
            )
            process.terminate()
            try:
                process.wait(timeout=10.0)
            except subprocess.TimeoutExpired:
                logger.warning(
                    "TTS server did not terminate within 10s, forcing shutdown..."
                )
                process.kill()
                process.wait()
            logger.info("TTS server process shut down successfully.")

        if log_file is not None:
            with contextlib.suppress(Exception):
                log_file.close()
