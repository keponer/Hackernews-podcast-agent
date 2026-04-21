"""Algolia Search API implementation of the Hacker News client."""

import time

import requests
from pydantic import ValidationError

from src.services.hackernews.clients.client import HackerNewsClient
from src.services.hackernews.models import Comment, Story
from src.utils.logger import get_logger

logger = get_logger(__name__)

_ALGOLIA_BASE_URL = "https://hn.algolia.com/api/v1"
_HTTP_TIMEOUT = 10.0


class HackerNewsAlgoliaClient(HackerNewsClient):
    """Implementation that calls the Algolia HN Search API."""

    def _hit_to_story(self, hit: dict) -> Story | None:  # type: ignore[type-arg]
        """Convert an Algolia search hit dict into a Story model."""
        try:
            # Note: We use the aliases (by, descendants, type) in the constructor
            # for consistency with how the Story model validates raw HN data.
            return Story(
                id=int(hit["objectID"]),
                title=hit["title"],
                url=hit.get("url"),
                by=hit.get("author"),
                score=hit.get("points"),
                time=hit.get("created_at_i"),
                descendants=hit.get("num_comments"),
                type="story",
            )
        except (KeyError, ValueError, ValidationError) as exc:
            logger.error("Failed to convert Algolia hit: %s", exc)
            return None

    def fetch_top_stories(self, count: int) -> list[Story]:
        """Algolia has no 'current top' endpoint."""
        raise NotImplementedError(
            "fetch_top_stories is not implemented for Algolia client"
        )

    def fetch_weekly_stories(self, count: int) -> list[Story]:
        """Fetch top stories from the last 7 days via Algolia Search API.

        Uses the /search endpoint (sorted by relevance/points) with
        created_at_i filter to get an exact 7-day window.
        """
        seven_days_ago = int(time.time() - (7 * 24 * 60 * 60))
        hits_to_request = min(count * 2, 1000)

        with requests.Session() as session:
            try:
                url = f"{_ALGOLIA_BASE_URL}/search"
                params = {
                    "tags": "story",
                    "numericFilters": f"created_at_i>{seven_days_ago},points>0",
                    "hitsPerPage": str(hits_to_request),
                }
                logger.info(
                    "Fetching weekly stories from Algolia: %s, params: %s",
                    url,
                    params,
                )
                resp = session.get(
                    url,
                    params=params,
                    timeout=_HTTP_TIMEOUT,
                )
                resp.raise_for_status()
                data = resp.json()
                logger.info("Algolia returned %d hits", len(data.get("hits", [])))
            except Exception as exc:
                logger.error("Failed to fetch weekly stories from Algolia: %s", exc)
                return []

        stories: list[Story] = []
        for hit in data.get("hits", []):
            story = self._hit_to_story(hit)
            if story is None:
                continue
            # Algolia tags filter usually handles this, but defensive check
            if story.story_type == "job":
                logger.info("Skipping job story from Algolia: %d", story.id)
                continue
            stories.append(story)

        # Sort by score descending
        stories.sort(key=lambda s: s.score or 0, reverse=True)
        return stories[:count]

    def fetch_story(self, story_id: int) -> Story | None:
        """Fetch a single story from Algolia by ID."""
        with requests.Session() as session:
            try:
                url = f"{_ALGOLIA_BASE_URL}/items/{story_id}"
                logger.info("Fetching item %d from Algolia: %s", story_id, url)
                resp = session.get(
                    url,
                    timeout=_HTTP_TIMEOUT,
                )
                resp.raise_for_status()
                # The items endpoint returns a different format
                # (hit-like but with children).
                # However, for simple story fields it maps similarly to hit.
                data = resp.json()
                # items endpoint returns id as int, but _hit_to_story expects
                # objectID as str
                if "objectID" not in data and "id" in data:
                    data["objectID"] = str(data["id"])
                if (
                    "points" not in data and "score" in data
                ):  # sometimes Algolia uses score/points inconsistently
                    data["points"] = data["score"]
                if "author" not in data and "by" in data:
                    data["author"] = data["by"]
                if "created_at_i" not in data and "time" in data:
                    data["created_at_i"] = data["time"]
                if "num_comments" not in data and "descendants" in data:
                    data["num_comments"] = data["descendants"]
                logger.info(
                    "Successfully fetched item %d from Algolia (title: %s)",
                    story_id,
                    data.get("title"),
                )
            except Exception as exc:
                logger.error("Failed to fetch story %d from Algolia: %s", story_id, exc)
                return None

        return self._hit_to_story(data)

    def fetch_comments(self, story_id: int, max_depth: int) -> list[Comment]:
        """Algolia doesn't serve nested comment trees."""
        raise NotImplementedError(
            "fetch_comments is not implemented for Algolia client"
        )
