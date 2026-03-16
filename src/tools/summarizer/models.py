"""Domain models for the Summarizer tool."""

from pydantic import BaseModel, Field


class ArticleSummary(BaseModel):
    """Podcast-ready summary of a single article.

    Designed to be consumed by the scriptwriter tool (Phase 2.3) to generate
    a ~5–10 minute per-story podcast segment. All sizing constraints are
    configured via environment variables (SUMMARY_ARTICLE_* settings).
    """

    title: str = Field(description="Original article title, kept for reference.")
    hook: str = Field(
        description=(
            "A 1–2 sentence 'why this matters' opener the host can read verbatim."
        )
    )
    key_points: list[str] = Field(
        description=(
            "3–5 bullet-point talking points, each ~20–30 words, "
            "covering the main ideas of the article."
        )
    )
    summary: str = Field(
        description=(
            "A narrative summary of the article suitable for reading aloud. "
            "Uses conversational, engaging language rather than academic prose."
        )
    )


class CommentsSummary(BaseModel):
    """Podcast-ready distillation of a story's comment thread.

    Designed to be consumed by the scriptwriter tool alongside the ArticleSummary
    to add community reaction and discussion to the podcast segment.
    """

    story_id: int = Field(
        description="HN item ID of the story these comments belong to."
    )
    total_comments_analyzed: int = Field(
        description="Number of comments processed to produce this summary."
    )
    key_insights: list[str] = Field(
        description=(
            "3–5 top community insights, each ~20–30 words. "
            "The most informative or expert observations from the thread."
        )
    )
    notable_perspectives: list[str] = Field(
        description=(
            "2–3 contrarian or expert viewpoints that add interesting tension "
            "or depth to the discussion."
        )
    )
    summary: str = Field(
        description=(
            "A narrative synthesis of the comment thread suitable for reading aloud. "
            "Focuses on substance and interesting disagreements."
        )
    )
