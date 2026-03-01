"""Hacker News API client interface and implementations."""

from .client import HackerNewsClient, get_client
from .mock_client import HackerNewsMockClient
from .real_client import HackerNewsRealClient

__all__ = [
    "HackerNewsClient",
    "HackerNewsMockClient",
    "HackerNewsRealClient",
    "get_client",
]
