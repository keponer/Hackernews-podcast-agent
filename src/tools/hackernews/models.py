"""Domain models for the Hacker News API.

Documentation:
    HN API items: https://github.com/HackerNews/API#items
"""

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Story(BaseModel):
    """Domain model for a Hacker News story.

    Parses directly from the HN API item JSON via `Story.model_validate(data)`.
    Field aliases map HN API names to clean domain names:
      - ``by``          → ``author``
      - ``descendants`` → ``num_comments``
      - ``type``        → ``story_type``

    Documentation:
        HN API items: https://github.com/HackerNews/API#items
    """

    model_config = ConfigDict(populate_by_name=True)

    id: int
    title: str
    url: str | None = None
    author: str | None = Field(None, alias="by")
    score: int | None = None
    time: int | None = None
    num_comments: int | None = Field(None, alias="descendants")
    story_type: str = Field("story", alias="type")
    text: str | None = None  # self-post body text (Ask HN, etc.)

    @model_validator(mode="before")
    @classmethod
    def reject_deleted_or_dead(cls, data: object) -> object:
        """Reject items that are deleted or marked dead by HN."""
        if isinstance(data, dict) and (data.get("deleted") or data.get("dead")):
            raise ValueError("Item is deleted or dead")
        return data


class Comment(BaseModel):
    """Domain model for a Hacker News comment.

    Parses directly from the HN API item JSON via `Comment.model_validate(data)`.
    Field aliases map HN API names to clean domain names:
      - ``by``     → ``author``
      - ``parent`` → ``parent_id``

    Documentation:
        HN API items: https://github.com/HackerNews/API#items
    """

    model_config = ConfigDict(populate_by_name=True)

    id: int
    author: str | None = Field(None, alias="by")
    text: str | None = None
    time: int | None = None
    parent_id: int | None = Field(None, alias="parent")
    children: list["Comment"] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def reject_deleted_or_dead(cls, data: object) -> object:
        """Reject items that are deleted or marked dead by HN."""
        if isinstance(data, dict) and (data.get("deleted") or data.get("dead")):
            raise ValueError("Item is deleted or dead")
        return data
