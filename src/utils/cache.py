"""SQLite-based cache implementation for pipeline caching and resume support."""

import contextlib
import json
import sqlite3
import time
from pathlib import Path
from typing import Any, cast

from src.config.settings import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class PipelineCache:
    """Manages local SQLite database for caching and session state."""

    def __init__(self, db_path: str | None = None) -> None:
        """Initialize the cache.

        Args:
            db_path: Path to the SQLite file. If None, uses settings.CACHE_DB_PATH.
                     Use ":memory:" for unit tests.
        """
        self.db_path = db_path or settings.CACHE_DB_PATH
        self.conn: sqlite3.Connection | None = None
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        """Get or open connection to the SQLite database."""
        if self.conn is not None:
            try:
                # Test connection is alive
                self.conn.execute("SELECT 1")
                return self.conn
            except sqlite3.ProgrammingError:
                self.conn = None

        if self.db_path != ":memory:":
            # Ensure output directory exists
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

        self.conn = sqlite3.connect(self.db_path)
        # Enable WAL mode for concurrency and performance (if not in-memory)
        if self.db_path != ":memory:":
            with contextlib.suppress(sqlite3.Error):
                self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.row_factory = sqlite3.Row
        return self.conn

    def _init_db(self) -> None:
        """Create necessary database tables if they do not exist."""
        conn = self._get_conn()
        with conn:
            # 1. General Key-Value Cache with Expiration
            conn.execute("""
                CREATE TABLE IF NOT EXISTS kv_cache (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    expires_at REAL
                )
                """)
            # Index for expiration queries
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_kv_cache_expires "
                "ON kv_cache(expires_at)"
            )

            # 2. Pipeline Session State
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    week INTEGER,
                    year INTEGER,
                    story_ids TEXT,
                    status TEXT,
                    updated_at REAL
                )
                """)

            # 3. Telegram Delivery Tracking
            conn.execute("""
                CREATE TABLE IF NOT EXISTS telegram_delivery (
                    session_id TEXT,
                    story_id INTEGER,
                    filename TEXT,
                    delivered_at REAL,
                    PRIMARY KEY (session_id, filename)
                )
                """)

    def get(self, key: str) -> str | None:
        """Retrieve a cached string value by key, checking expiration."""
        conn = self._get_conn()
        now = time.time()
        try:
            cursor = conn.execute(
                "SELECT value, expires_at FROM kv_cache WHERE key = ?", (key,)
            )
            row = cursor.fetchone()
            if row:
                expires_at = row["expires_at"]
                if expires_at is not None and expires_at < now:
                    # Expired entry, delete it asynchronously/immediately
                    with conn:
                        conn.execute("DELETE FROM kv_cache WHERE key = ?", (key,))
                    return None
                return cast(str, row["value"])
        except sqlite3.Error as e:
            logger.error("Failed to read from cache key '%s': %s", key, e)
        return None

    def set(self, key: str, value: str, ttl_seconds: int | None = None) -> None:
        """Store a string value in cache with an optional TTL."""
        conn = self._get_conn()
        expires_at = (time.time() + ttl_seconds) if ttl_seconds is not None else None
        try:
            with conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO kv_cache (key, value, expires_at)
                    VALUES (?, ?, ?)
                    """,
                    (key, value, expires_at),
                )
        except sqlite3.Error as e:
            logger.error("Failed to write to cache key '%s': %s", key, e)

    def get_json(self, key: str) -> Any | None:
        """Retrieve a cached value and parse it as JSON."""
        val = self.get(key)
        if val is not None:
            try:
                return json.loads(val)
            except json.JSONDecodeError as e:
                logger.error("Failed to parse cached JSON for key '%s': %s", key, e)
        return None

    def set_json(self, key: str, value: Any, ttl_seconds: int | None = None) -> None:
        """Serialize a value as JSON and store it in cache."""
        try:
            val_str = json.dumps(value)
            self.set(key, val_str, ttl_seconds)
        except (TypeError, ValueError) as e:
            logger.error("Failed to serialize JSON for cache key '%s': %s", key, e)

    # --- Session Management ---

    def get_latest_session(self, week: int, year: int) -> dict[str, Any] | None:
        """Retrieve the latest session details for the given calendar week and year."""
        conn = self._get_conn()
        try:
            cursor = conn.execute(
                """
                SELECT session_id, story_ids, status, updated_at
                FROM sessions
                WHERE week = ? AND year = ?
                ORDER BY updated_at DESC LIMIT 1
                """,
                (week, year),
            )
            row = cursor.fetchone()
            if row:
                story_ids_str = row["story_ids"]
                story_ids = json.loads(story_ids_str) if story_ids_str else []
                return {
                    "session_id": row["session_id"],
                    "story_ids": story_ids,
                    "status": row["status"],
                    "updated_at": row["updated_at"],
                }
        except sqlite3.Error as e:
            logger.error(
                "Failed to query latest session for week %d-%d: %s", week, year, e
            )
        return None

    def set_session(
        self, session_id: str, week: int, year: int, story_ids: list[int], status: str
    ) -> None:
        """Save or update session state in the database."""
        conn = self._get_conn()
        story_ids_str = json.dumps(story_ids)
        now = time.time()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO sessions
                        (session_id, week, year, story_ids, status, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (session_id, week, year, story_ids_str, status, now),
                )
        except sqlite3.Error as e:
            logger.error("Failed to save session '%s': %s", session_id, e)

    def set_session_status(self, session_id: str, status: str) -> None:
        """Update only the status of an existing session."""
        conn = self._get_conn()
        now = time.time()
        try:
            with conn:
                conn.execute(
                    "UPDATE sessions SET status = ?, updated_at = ? "
                    "WHERE session_id = ?",
                    (status, now, session_id),
                )
        except sqlite3.Error as e:
            logger.error("Failed to update status for session '%s': %s", session_id, e)

    def session_exists(self, session_id: str) -> bool:
        """Check if a session with the given ID exists in the database."""
        conn = self._get_conn()
        try:
            cursor = conn.execute(
                "SELECT 1 FROM sessions WHERE session_id = ?", (session_id,)
            )
            return cursor.fetchone() is not None
        except sqlite3.Error:
            return False

    # --- Telegram Delivery Tracking ---

    def is_delivered(self, session_id: str, filename: str) -> bool:
        """Check if a specific file has already been delivered in this session."""
        conn = self._get_conn()
        try:
            cursor = conn.execute(
                """
                SELECT 1 FROM telegram_delivery
                WHERE session_id = ? AND filename = ?
                """,
                (session_id, filename),
            )
            return cursor.fetchone() is not None
        except sqlite3.Error as e:
            logger.error(
                "Failed to check delivery status for '%s' in session '%s': %s",
                filename,
                session_id,
                e,
            )
            return False

    def mark_delivered(
        self, session_id: str, story_id: int | None, filename: str
    ) -> None:
        """Mark a file as successfully delivered to Telegram."""
        conn = self._get_conn()
        now = time.time()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO telegram_delivery
                        (session_id, story_id, filename, delivered_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (session_id, story_id, filename, now),
                )
        except sqlite3.Error as e:
            logger.error(
                "Failed to mark delivered for '%s' in session '%s': %s",
                filename,
                session_id,
                e,
            )

    # --- Utility Methods ---

    def clear(self) -> None:
        """Clear all tables in the database."""
        conn = self._get_conn()
        try:
            with conn:
                conn.execute("DELETE FROM kv_cache")
                conn.execute("DELETE FROM sessions")
                conn.execute("DELETE FROM telegram_delivery")
        except sqlite3.Error as e:
            logger.error("Failed to clear cache: %s", e)

    def close(self) -> None:
        """Close the SQLite database connection."""
        if self.conn is not None:
            with contextlib.suppress(sqlite3.Error):
                self.conn.close()
            self.conn = None


# Global singleton cache instance using settings configuration
cache = PipelineCache()
