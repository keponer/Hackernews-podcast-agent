"""Firebase implementation of the Hacker News API client."""

import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from pydantic import ValidationError

from src.services.hackernews.clients.client import HackerNewsClient
from src.services.hackernews.models import Comment, Story
from src.utils.logger import get_logger

logger = get_logger(__name__)

_HN_BASE_URL = "https://hacker-news.firebaseio.com/v0"
_HTTP_TIMEOUT = 10.0


class HackerNewsFirebaseClient(HackerNewsClient):
    """Implementation that calls the live HN Firebase API."""

    def _fetch_item(self, session: requests.Session, item_id: int) -> dict | None:  # type: ignore[type-arg]
        try:
            url = f"{_HN_BASE_URL}/item/{item_id}.json"
            logger.info("Fetching HN item %d: %s", item_id, url)
            resp = session.get(url, timeout=_HTTP_TIMEOUT)
            resp.raise_for_status()
            return resp.json()  # type: ignore[no-any-return]
        except Exception as exc:
            logger.error("Failed to fetch HN item %d: %s", item_id, exc)
            return None

    def _fetch_story_ids(
        self, session: requests.Session, endpoint: str, count: int
    ) -> list[int]:
        """Fetch up to count IDs from a list endpoint (e.g. topstories, beststories)."""
        url = f"{_HN_BASE_URL}/{endpoint}.json"
        logger.info("Fetching story IDs from endpoint: %s", url)
        resp = session.get(url, timeout=_HTTP_TIMEOUT)
        resp.raise_for_status()
        ids: list[int] = resp.json()
        logger.info("Fetched %d IDs from %s", len(ids), endpoint)
        return ids[:count]

    def _fetch_comment_tree(
        self,
        session: requests.Session,
        kid_ids: list[int],
        max_depth: int,
        current_depth: int = 0,
    ) -> list[Comment]:
        if current_depth >= max_depth or not kid_ids:
            return []

        comments: list[Comment] = []
        for kid_id in kid_ids:
            data = self._fetch_item(session, kid_id)
            if data is None:
                continue
            try:
                comment = Comment.model_validate(data)
            except (ValidationError, ValueError):
                continue

            child_ids: list[int] = data.get("kids", [])
            comment.children = self._fetch_comment_tree(
                session, child_ids, max_depth, current_depth + 1
            )
            comments.append(comment)

        return comments

    def fetch_top_stories(self, count: int) -> list[Story]:
        with requests.Session() as session:
            # fetch 2x to allow filtering of job postings
            ids = self._fetch_story_ids(session, "topstories", count * 2)

            stories: list[Story] = []
            with ThreadPoolExecutor(max_workers=10) as pool:
                futures = {
                    pool.submit(self._fetch_item, session, sid): sid for sid in ids
                }
                for future in as_completed(futures):
                    data = future.result()
                    if data is None:
                        continue
                    try:
                        story = Story.model_validate(data)
                    except (ValidationError, ValueError) as exc:
                        sid = futures[future]
                        logger.error("Failed validating story %s: %s", sid, exc)
                        continue

                    if story.story_type == "job":
                        logger.info("Skipping job story: %d", story.id)
                        continue

                    stories.append(story)
                    if len(stories) >= count:
                        break

        stories.sort(key=lambda s: s.score or 0, reverse=True)
        return stories[:count]

    def fetch_weekly_stories(self, count: int) -> list[Story]:
        """Fetch top stories from the last 7 days.

        Note: Currently uses Firebase `/beststories.json` (top ~200 all-time recent)
        and filters by time.
        Future improvement: Implement Option 2 using the Algolia HN Search API for
        100% exact "top of past 7 days" querying if Firebase `/beststories` proves
        too narrow to capture the full week's hits.
        """
        seven_days_ago = int(time.time() - (7 * 24 * 60 * 60))

        with requests.Session() as session:
            # fetch all ~200 best stories to give us a large filtering pool
            ids = self._fetch_story_ids(session, "beststories", 200)

            stories: list[Story] = []
            with ThreadPoolExecutor(max_workers=10) as pool:
                futures = {
                    pool.submit(self._fetch_item, session, sid): sid for sid in ids
                }
                for future in as_completed(futures):
                    data = future.result()
                    if data is None:
                        continue
                    try:
                        story = Story.model_validate(data)
                    except (ValidationError, ValueError) as exc:
                        sid = futures[future]
                        logger.error("Failed validating story %s: %s", sid, exc)
                        continue

                    # Filter: no jobs, must be <= 7 days old
                    if story.story_type == "job":
                        logger.info("Skipping job story: %d", story.id)
                        continue
                    if not story.time or story.time < seven_days_ago:
                        logger.info("Skipping story %d: too old", story.id)
                        continue

                    stories.append(story)
                    # We do NOT break early here because beststories is sorted by an
                    # opaque "bestness" algorithm, but we want the top N by score
                    # for the week. We'll collect all valid weekly stories and
                    # sort later.

        stories.sort(key=lambda s: s.score or 0, reverse=True)
        return stories[:count]

    def fetch_story(self, story_id: int) -> Story | None:
        with requests.Session() as session:
            data = self._fetch_item(session, story_id)
            if data is None:
                return None
            try:
                return Story.model_validate(data)
            except (ValidationError, ValueError):
                return None

    def fetch_comments(self, story_id: int, max_depth: int) -> list[Comment]:
        with requests.Session() as session:
            data = self._fetch_item(session, story_id)
            if data is None:
                return []
            kid_ids: list[int] = data.get("kids", [])
            return self._fetch_comment_tree(session, kid_ids, max_depth)
