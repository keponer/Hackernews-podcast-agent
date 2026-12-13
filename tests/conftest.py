import contextlib
from collections.abc import Iterator

import pytest

from src.config.settings import Settings


@pytest.fixture
def app_settings() -> Settings:
    """Provide a test Settings instance."""
    return Settings()


@pytest.fixture(autouse=True)
def setup_test_cache() -> Iterator[None]:
    """Isolate the global cache to an in-memory database and clear it for each test."""
    from src.utils.cache import cache

    # Backup the original db path
    original_db_path = cache.db_path
    cache.db_path = ":memory:"
    # Reset connection to force recreation
    if cache.conn is not None:
        with contextlib.suppress(Exception):
            cache.conn.close()
        cache.conn = None

    cache._init_db()
    cache.clear()

    yield

    cache.clear()
    if cache.conn is not None:
        with contextlib.suppress(Exception):
            cache.conn.close()
        cache.conn = None
    cache.db_path = original_db_path
