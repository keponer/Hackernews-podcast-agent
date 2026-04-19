"""Unit tests for the HackerNewsAlgoliaClient."""

import time
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
import requests

from src.services.hackernews.clients.algolia_client import HackerNewsAlgoliaClient
from src.services.hackernews.models import Story


@pytest.fixture
def algolia_client() -> HackerNewsAlgoliaClient:
    return HackerNewsAlgoliaClient()


@pytest.fixture
def algolia_search_response() -> dict[str, Any]:
    """Minimal Algolia /search response with 3 story hits."""
    return {
        "hits": [
            {
                "objectID": "40000001",
                "title": "Algolia Story One",
                "url": "https://example.com/one",
                "author": "alice",
                "points": 500,
                "created_at_i": int(time.time()) - 3600,
                "num_comments": 120,
                "_tags": ["story", "author_alice", "story_40000001"],
            },
            {
                "objectID": "40000002",
                "title": "Algolia Story Two",
                "url": "https://example.com/two",
                "author": "bob",
                "points": 300,
                "created_at_i": int(time.time()) - 7200,
                "num_comments": 80,
                "_tags": ["story", "author_bob", "story_40000002"],
            },
            {
                "objectID": "40000003",
                "title": "Algolia Story Three",
                "url": None,
                "author": "carol",
                "points": 100,
                "created_at_i": int(time.time()) - 10800,
                "num_comments": 30,
                "_tags": ["story", "author_carol", "story_40000003"],
            },
        ],
        "nbHits": 3,
        "page": 0,
        "hitsPerPage": 6,
    }


def test_hit_to_story_success(algolia_client: HackerNewsAlgoliaClient) -> None:
    hit = {
        "objectID": "12345",
        "title": "Test Title",
        "url": "http://test.com",
        "author": "testuser",
        "points": 100,
        "created_at_i": 1600000000,
        "num_comments": 10,
    }
    story = algolia_client._hit_to_story(hit)
    assert story is not None
    assert story.id == 12345
    assert story.title == "Test Title"
    assert story.author == "testuser"
    assert story.score == 100
    assert story.time == 1600000000
    assert story.num_comments == 10


def test_hit_to_story_invalid(algolia_client: HackerNewsAlgoliaClient) -> None:
    # Missing required 'title'
    hit = {
        "objectID": "12345",
        "points": 100,
    }
    story = algolia_client._hit_to_story(hit)
    assert story is None


def test_fetch_weekly_stories_success(
    algolia_client: HackerNewsAlgoliaClient, algolia_search_response: dict[str, Any]
) -> None:
    with patch("requests.Session.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.json.return_value = algolia_search_response
        mock_resp.raise_for_status.return_value = None
        mock_get.return_value = mock_resp

        stories = algolia_client.fetch_weekly_stories(count=2)

        assert len(stories) == 2
        assert stories[0].score == 500
        assert stories[1].score == 300
        assert all(isinstance(s, Story) for s in stories)

        # Verify query params
        args, kwargs = mock_get.call_args
        params = kwargs.get("params")
        assert params["tags"] == "story"
        assert "created_at_i>" in params["numericFilters"]
        assert params["hitsPerPage"] == "4"


def test_fetch_weekly_stories_http_error(
    algolia_client: HackerNewsAlgoliaClient,
) -> None:
    with patch("requests.Session.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.raise_for_status.side_effect = requests.HTTPError("Bad Request")
        mock_get.return_value = mock_resp

        stories = algolia_client.fetch_weekly_stories(count=5)
        assert stories == []


def test_fetch_story_success(algolia_client: HackerNewsAlgoliaClient) -> None:
    item_data = {
        "id": 12345,
        "title": "Algolia Item",
        "score": 200,
        "by": "user1",
        "time": 1600000000,
        "descendants": 15,
    }
    with patch("requests.Session.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.json.return_value = item_data
        mock_resp.raise_for_status.return_value = None
        mock_get.return_value = mock_resp

        story = algolia_client.fetch_story(story_id=12345)

        assert story is not None
        assert story.id == 12345
        assert story.title == "Algolia Item"
        assert story.score == 200


def test_fetch_story_error(algolia_client: HackerNewsAlgoliaClient) -> None:
    with patch("requests.Session.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.raise_for_status.side_effect = Exception("Not Found")
        mock_get.return_value = mock_resp

        story = algolia_client.fetch_story(story_id=999)
        assert story is None


def test_fetch_top_stories_not_implemented(
    algolia_client: HackerNewsAlgoliaClient,
) -> None:
    with pytest.raises(
        NotImplementedError, match="fetch_top_stories is not implemented"
    ):
        algolia_client.fetch_top_stories(count=10)


def test_fetch_comments_not_implemented(
    algolia_client: HackerNewsAlgoliaClient,
) -> None:
    with pytest.raises(NotImplementedError, match="fetch_comments is not implemented"):
        algolia_client.fetch_comments(story_id=123, max_depth=3)
