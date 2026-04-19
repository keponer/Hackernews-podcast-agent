"""Unit tests for the HackerNewsFirebaseClient."""

import time
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
import requests

from src.services.hackernews.clients.firebase_client import HackerNewsFirebaseClient


@pytest.fixture
def firebase_client() -> HackerNewsFirebaseClient:
    return HackerNewsFirebaseClient()


@pytest.fixture
def mock_story_data() -> dict[str, Any]:
    return {
        "id": 1,
        "title": "Test Story",
        "url": "https://example.com",
        "by": "testuser",
        "score": 100,
        "time": int(time.time()) - 3600,
        "descendants": 10,
        "type": "story",
    }


@pytest.fixture
def mock_comment_data() -> dict[str, Any]:
    return {
        "id": 101,
        "by": "commenter",
        "text": "Great story!",
        "time": int(time.time()) - 1800,
        "type": "comment",
        "kids": [201, 202],
    }


def test_fetch_item_success(
    firebase_client: HackerNewsFirebaseClient, mock_story_data: dict[str, Any]
) -> None:
    with patch("requests.Session.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.json.return_value = mock_story_data
        mock_resp.raise_for_status.return_value = None
        mock_get.return_value = mock_resp

        with requests.Session() as session:
            data = firebase_client._fetch_item(session, 1)

        assert data == mock_story_data
        mock_get.assert_called_once_with(
            "https://hacker-news.firebaseio.com/v0/item/1.json", timeout=10.0
        )


def test_fetch_item_failure(firebase_client: HackerNewsFirebaseClient) -> None:
    with patch("requests.Session.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.raise_for_status.side_effect = requests.HTTPError("Not Found")
        mock_get.return_value = mock_resp

        with requests.Session() as session:
            data = firebase_client._fetch_item(session, 999)

        assert data is None


def test_fetch_story_ids_success(firebase_client: HackerNewsFirebaseClient) -> None:
    with patch("requests.Session.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.json.return_value = [1, 2, 3, 4, 5]
        mock_resp.raise_for_status.return_value = None
        mock_get.return_value = mock_resp

        with requests.Session() as session:
            ids = firebase_client._fetch_story_ids(session, "topstories", 3)

        assert ids == [1, 2, 3]
        mock_get.assert_called_once_with(
            "https://hacker-news.firebaseio.com/v0/topstories.json", timeout=10.0
        )


def test_fetch_top_stories(firebase_client: HackerNewsFirebaseClient) -> None:
    # ids 1-5, sid 3 is a job
    # We use a patch for as_completed to ensure deterministic order in the test
    story_ids = [1, 2, 3, 4, 5]
    mock_items = {
        1: {"id": 1, "type": "story", "score": 100, "title": "S1"},
        2: {"id": 2, "type": "story", "score": 200, "title": "S2"},
        3: {"id": 3, "type": "job", "score": 50, "title": "J3"},
        4: {"id": 4, "type": "story", "score": 150, "title": "S4"},
        5: {"id": 5, "type": "story", "score": 50, "title": "S5"},
    }

    with (
        patch.object(HackerNewsFirebaseClient, "_fetch_story_ids") as mock_ids,
        patch.object(HackerNewsFirebaseClient, "_fetch_item") as mock_item,
        patch(
            "src.services.hackernews.clients.firebase_client.as_completed"
        ) as mock_as_completed,
    ):
        mock_ids.return_value = story_ids
        mock_item.side_effect = lambda _session, sid: mock_items.get(sid)

        # Create mock futures that return the items in order 1, 2, 3, 4, 5
        mock_futures = []
        for sid in story_ids:
            f = MagicMock()
            f.result.return_value = mock_items[sid]
            mock_futures.append(f)

        mock_as_completed.return_value = mock_futures

        stories = firebase_client.fetch_top_stories(count=2)

        # Current code behavior: breaks as soon as 2 stories are found.
        # It should see S1 and S2, then break.
        # Then it sorts [S1, S2] -> [S2, S1]
        assert len(stories) == 2
        assert stories[0].id == 2
        assert stories[1].id == 1
        mock_ids.assert_called_once()


def test_fetch_weekly_stories(firebase_client: HackerNewsFirebaseClient) -> None:
    now = int(time.time())
    eight_days_ago = now - (8 * 24 * 60 * 60)
    six_days_ago = now - (6 * 24 * 60 * 60)

    story_ids = [1, 2, 3]
    mock_items = {
        1: {
            "id": 1,
            "type": "story",
            "score": 100,
            "time": six_days_ago,
            "title": "Recent",
        },
        2: {
            "id": 2,
            "type": "story",
            "score": 500,
            "time": eight_days_ago,
            "title": "Old",
        },
        3: {"id": 3, "type": "job", "score": 200, "time": six_days_ago, "title": "Job"},
    }

    with (
        patch.object(HackerNewsFirebaseClient, "_fetch_story_ids") as mock_ids,
        patch.object(HackerNewsFirebaseClient, "_fetch_item") as mock_item,
    ):
        mock_ids.return_value = story_ids
        mock_item.side_effect = lambda _session, sid: mock_items.get(sid)

        stories = firebase_client.fetch_weekly_stories(count=5)

        # Only 'Recent' should be included
        assert len(stories) == 1
        assert stories[0].id == 1


def test_fetch_comment_tree_recursion(
    firebase_client: HackerNewsFirebaseClient,
) -> None:
    # 101 has kids [201, 202]. 201 has kid [301]. 301 is at depth 2 (max_depth 2).
    # sid 101 is not fetched here, we start with kid_ids
    mock_items = {
        101: {
            "id": 101,
            "type": "comment",
            "by": "u1",
            "text": "C101",
            "kids": [201, 202],
        },
        201: {"id": 201, "type": "comment", "by": "u2", "text": "C201", "kids": [301]},
        202: {"id": 202, "type": "comment", "by": "u3", "text": "C202"},
        301: {"id": 301, "type": "comment", "by": "u4", "text": "C301"},
    }

    with patch.object(HackerNewsFirebaseClient, "_fetch_item") as mock_item:
        mock_item.side_effect = lambda _session, sid: mock_items.get(sid)

        with requests.Session() as session:
            # depth 0: 201, 202. depth 1: 301 (kid of 201).
            comments = firebase_client._fetch_comment_tree(
                session, [201, 202], max_depth=2
            )

        assert len(comments) == 2
        assert comments[0].id == 201
        assert comments[1].id == 202
        # Check recursion
        assert len(comments[0].children) == 1
        assert comments[0].children[0].id == 301
        # Check max depth (301 should have no children if we hit limit)
        assert len(comments[0].children[0].children) == 0


def test_fetch_story_success_integration(
    firebase_client: HackerNewsFirebaseClient, mock_story_data: dict[str, Any]
) -> None:
    with patch.object(HackerNewsFirebaseClient, "_fetch_item") as mock_item:
        mock_item.return_value = mock_story_data
        story = firebase_client.fetch_story(1)
        assert story is not None
        assert story.id == 1
        assert story.title == "Test Story"


def test_fetch_comments_entry_point(
    firebase_client: HackerNewsFirebaseClient, mock_story_data: dict[str, Any]
) -> None:
    # Story has kids [101]
    mock_story_data["kids"] = [101]
    mock_comment = {"id": 101, "type": "comment", "by": "u1", "text": "C1"}

    with patch.object(HackerNewsFirebaseClient, "_fetch_item") as mock_item:
        # First call fetches story, second call fetches kid 101
        mock_item.side_effect = [mock_story_data, mock_comment]

        comments = firebase_client.fetch_comments(1, max_depth=1)

        assert len(comments) == 1
        assert comments[0].id == 101
