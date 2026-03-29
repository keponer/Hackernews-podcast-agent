"""Integration test configuration.

Loads .env.test into os.environ **before** any test modules are collected,
then re-instantiates the pydantic-settings singletons so they pick up the
new values.

This keeps the production settings classes untouched — they still only
read from ``.env``.  The override happens exclusively in the test process.
"""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv


def pytest_configure() -> None:
    """Load integration-specific env vars from .env.test (if it exists).

    This hook runs before collection, so the env vars are available when
    pydantic-settings instantiates Settings / TTSSettings / etc.
    After loading, we re-instantiate every settings singleton so they
    reflect the .env.test values instead of stale .env values.
    """
    env_test = Path(__file__).resolve().parents[2] / ".env.test"
    if env_test.is_file():
        load_dotenv(env_test, override=True)
        _reload_settings_singletons()


def _reload_settings_singletons() -> None:
    """Re-instantiate all module-level settings singletons.

    The settings modules create a global instance at import time
    (e.g. ``settings = Settings()``).  After we inject .env.test into
    ``os.environ`` we need to recreate those instances so they pick up
    the overridden values.
    """
    import src.config.scriptwriter_settings as _scriptwriter_mod
    import src.config.settings as _settings_mod
    import src.config.summarizer_settings as _summarizer_mod
    import src.config.tts_settings as _tts_mod

    _settings_mod.settings = _settings_mod.Settings()
    _summarizer_mod.summarizer_settings = _summarizer_mod.SummarizerSettings()
    _scriptwriter_mod.scriptwriter_settings = _scriptwriter_mod.ScriptWriterSettings()
    _tts_mod.tts_settings = _tts_mod.TTSSettings()
