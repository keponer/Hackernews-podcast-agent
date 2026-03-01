from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages


class BaseAgentState(TypedDict):
    """Base state for all agents in the hackernews-podcast-agent."""

    messages: Annotated[list[object], add_messages]
    context: str
    step_count: int
    errors: list[str]
