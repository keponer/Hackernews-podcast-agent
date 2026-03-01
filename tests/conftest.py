import pytest

from src.config.settings import Settings


@pytest.fixture
def app_settings() -> Settings:
    """Provide a test Settings instance."""
    return Settings()
