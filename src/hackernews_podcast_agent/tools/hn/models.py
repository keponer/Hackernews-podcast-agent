from dataclasses import dataclass
from typing import Optional, List

@dataclass
class HNStory:
    """Domain model for a HackerNews story."""
    id: int
    title: str
    url: Optional[str] = None
    by: Optional[str] = None
    score: Optional[int] = None
    time: Optional[int] = None
    descendants: Optional[int] = None  # Number of comments
    text: Optional[str] = None
