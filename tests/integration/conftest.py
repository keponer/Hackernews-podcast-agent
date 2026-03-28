"""Integration test configuration.

Loads .env.test into os.environ **before** any test modules are collected.
pydantic-settings gives env vars higher priority than env_file, so values
from .env.test will override anything set in the production .env file —
without touching the production settings classes.
"""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv


def pytest_configure() -> None:
    """Load integration-specific env vars from .env.test (if it exists).

    This hook runs before collection, so the env vars are available when
    pydantic-settings instantiates Settings / TTSSettings / etc.
    """
    env_test = Path(__file__).resolve().parents[2] / ".env.test"
    if env_test.is_file():
        load_dotenv(env_test, override=True)
