import time

import pytest

from src.utils.cache import PipelineCache


@pytest.fixture
def temp_cache() -> PipelineCache:
    """Fixture providing a fresh in-memory cache instance."""
    return PipelineCache(db_path=":memory:")


def test_key_value_operations(temp_cache: PipelineCache) -> None:
    """Test standard get/set operations."""
    assert temp_cache.get("nonexistent") is None

    temp_cache.set("key1", "value1")
    assert temp_cache.get("key1") == "value1"

    # Test insert or replace
    temp_cache.set("key1", "value2")
    assert temp_cache.get("key1") == "value2"


def test_json_operations(temp_cache: PipelineCache) -> None:
    """Test get_json/set_json operations."""
    assert temp_cache.get_json("nonexistent") is None

    data = {"name": "Test Item", "scores": [1, 2, 3], "nested": {"active": True}}
    temp_cache.set_json("data1", data)
    assert temp_cache.get_json("data1") == data


def test_ttl_expiration(
    temp_cache: PipelineCache, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test that keys expire correctly after their TTL."""
    current_time = 1000.0
    monkeypatch.setattr(time, "time", lambda: current_time)

    # Cache with 10s TTL
    temp_cache.set("temp_key", "temp_val", ttl_seconds=10)
    assert temp_cache.get("temp_key") == "temp_val"

    # Move time forward by 5 seconds (not expired yet)
    current_time += 5.0
    assert temp_cache.get("temp_key") == "temp_val"

    # Move time forward by 6 more seconds (total 11s elapsed, expired)
    current_time += 6.0
    assert temp_cache.get("temp_key") is None


def test_session_management(temp_cache: PipelineCache) -> None:
    """Test pipeline session creation, retrieval, and status updates."""
    # Retrieve on empty DB
    assert temp_cache.get_latest_session(week=22, year=2026) is None
    assert not temp_cache.session_exists("podcast_22_2026_0")

    # Set session
    temp_cache.set_session(
        session_id="podcast_22_2026_0",
        week=22,
        year=2026,
        story_ids=[123, 456],
        status="started",
    )
    assert temp_cache.session_exists("podcast_22_2026_0")

    # Fetch latest session
    latest = temp_cache.get_latest_session(week=22, year=2026)
    assert latest is not None
    assert latest["session_id"] == "podcast_22_2026_0"
    assert latest["story_ids"] == [123, 456]
    assert latest["status"] == "started"

    # Set another (newer) session
    time.sleep(0.01)  # Ensure updated_at is different
    temp_cache.set_session(
        session_id="podcast_22_2026_1",
        week=22,
        year=2026,
        story_ids=[789],
        status="completed",
    )

    latest = temp_cache.get_latest_session(week=22, year=2026)
    assert latest is not None
    assert latest["session_id"] == "podcast_22_2026_1"
    assert latest["story_ids"] == [789]
    assert latest["status"] == "completed"

    # Update session status
    temp_cache.set_session_status("podcast_22_2026_0", "failed")
    # Verify status changed but latest is still 1 due to order of update
    latest = temp_cache.get_latest_session(week=22, year=2026)
    assert latest is not None
    assert latest["session_id"] == "podcast_22_2026_0"  # Now newest updated_at
    assert latest["status"] == "failed"


def test_telegram_delivery_tracking(temp_cache: PipelineCache) -> None:
    """Test recording and checking Telegram delivery status."""
    session_id = "podcast_22_2026_0"
    filename = "001-story-title.mp3"

    assert not temp_cache.is_delivered(session_id, filename)

    temp_cache.mark_delivered(session_id, story_id=123, filename=filename)
    assert temp_cache.is_delivered(session_id, filename)

    # Different session should not show as delivered
    assert not temp_cache.is_delivered("podcast_22_2026_1", filename)


def test_clear_cache(temp_cache: PipelineCache) -> None:
    """Test clearing all data from the database."""
    temp_cache.set("key", "val")
    temp_cache.set_session("session", 22, 2026, [1], "started")
    temp_cache.mark_delivered("session", 1, "file.mp3")

    temp_cache.clear()

    assert temp_cache.get("key") is None
    assert temp_cache.get_latest_session(22, 2026) is None
    assert not temp_cache.is_delivered("session", "file.mp3")
