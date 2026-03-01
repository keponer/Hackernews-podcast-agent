from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Story:
    """Domain model for a Hacker News story.

    Documentation:
        HN API items: https://github.com/HackerNews/API#items
    """

    id: int
    title: str
    url: Optional[str] = None
    author: Optional[str] = None
    score: Optional[int] = None
    time: Optional[int] = None
    num_comments: Optional[int] = None  # maps to 'descendants' in HN API
    story_type: str = "story"  # "story", "job", "poll", etc.
    text: Optional[str] = None  # self-post body text (Ask HN etc.)


@dataclass
class Comment:
    """Domain model for a Hacker News comment.

    Documentation:
        HN API items: https://github.com/HackerNews/API#items
    """

    id: int
    author: Optional[str] = None
    text: Optional[str] = None
    time: Optional[int] = None
    parent_id: Optional[int] = None
    children: list["Comment"] = field(default_factory=list)
