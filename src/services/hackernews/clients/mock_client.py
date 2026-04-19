"""Mock implementation of the Hacker News API client."""

from src.services.hackernews.clients.client import HackerNewsClient
from src.services.hackernews.models import Comment, Story
from src.utils.logger import get_logger

logger = get_logger(__name__)


class HackerNewsMockClient(HackerNewsClient):
    """Implementation that returns realistic stub data for testing."""

    _MOCK_TITLES = [
        "Show HN: I built a Rust compiler in Python",
        "Why SQLite is the most deployed database in the world",
        "The state of WebAssembly in 2026",
        "Apple releases M5 chip with neural engine improvements",
        "How we scaled our startup to 1 M users with zero downtime",
        "Ask HN: What's your favourite underrated programming language?",
        "Reflections on 10 years of open-source software",
        "New research on large-language model reasoning capabilities",
        "The hidden cost of microservices",
        "Goodbye JavaScript fatigue: a practical guide to simplicity",
    ]

    _MOCK_URLS: list[str | None] = [
        "https://example.com/rust-compiler-in-python",
        "https://example.com/sqlite-deployed",
        "https://example.com/webassembly-2026",
        "https://example.com/apple-m5",
        "https://example.com/scaling-1m-users",
        None,  # Ask HN — no URL
        "https://example.com/10-years-open-source",
        "https://example.com/llm-reasoning",
        "https://example.com/microservices-cost",
        "https://example.com/goodbye-js-fatigue",
    ]

    def _make_mock_story(self, index: int) -> Story:
        return Story(
            id=40_000_000 + index,
            title=self._MOCK_TITLES[index % len(self._MOCK_TITLES)],
            url=self._MOCK_URLS[index % len(self._MOCK_URLS)],
            by=f"user_{index + 1}",
            score=500 - index * 30,
            time=1_700_000_000 + index * 3_600,
            descendants=100 - index * 5,
            type="story",
        )

    def fetch_top_stories(self, count: int) -> list[Story]:
        logger.info("MockClient: returning %d stub top stories", count)
        return [self._make_mock_story(i) for i in range(count)]

    def fetch_weekly_stories(self, count: int) -> list[Story]:
        logger.info("MockClient: returning %d stub weekly stories", count)
        # Just return the same mock data, offset slightly for variety
        return [self._make_mock_story(i + 3) for i in range(count)]

    def fetch_story(self, story_id: int) -> Story | None:
        logger.info("MockClient: returning stub story for id=%d", story_id)
        return self._make_mock_story(story_id % 10)

    def fetch_comments(self, story_id: int, _max_depth: int) -> list[Comment]:
        logger.info("MockClient: returning stub comments for story_id=%d", story_id)
        return [
            Comment(
                id=story_id * 100 + i,
                by=f"commenter_{i}",
                text=f"Mock comment #{i} on story {story_id}. Really insightful stuff.",
                time=1_700_000_000 + i * 600,
                parent=story_id,
            )
            for i in range(5)
        ]
