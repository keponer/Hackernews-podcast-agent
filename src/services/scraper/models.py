from pydantic import BaseModel, Field


class ArticleContent(BaseModel):
    """Domain model for scraped article content."""

    url: str
    title: str = Field(default="")
    text: str = Field(default="")
    author: str | None = Field(default=None)
    published_date: str | None = Field(default=None)
    error: str | None = Field(default=None)
