from dataclasses import dataclass, field


@dataclass
class Story:
    """Domain model for a Hacker News story.

    Documentation:
        HN API items: https://github.com/HackerNews/API#items
    """

    id: int
    title: str
    url: str | None = None
    author: str | None = None
    score: int | None = None
    time: int | None = None
    num_comments: int | None = None  # maps to 'descendants' in HN API
    story_type: str = "story"  # "story", "job", "poll", etc.
    text: str | None = None  # self-post body text (Ask HN etc.)


@dataclass
class Comment:
    """Domain model for a Hacker News comment.

    Documentation:
        HN API items: https://github.com/HackerNews/API#items
    """

    id: int
    author: str | None = None
    text: str | None = None
    time: int | None = None
    parent_id: int | None = None
    children: list["Comment"] = field(default_factory=list)
