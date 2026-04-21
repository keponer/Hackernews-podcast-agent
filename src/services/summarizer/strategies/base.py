from abc import ABC, abstractmethod


class ReductionStrategy(ABC):
    """Abstract base class for text reduction strategies."""

    @abstractmethod
    def reduce(self, text: str, max_tokens: int) -> str:
        """Reduces the input text to fit within the maximum token limit.

        Args:
            text: The original text.
            max_tokens: The maximum number of tokens allowed.

        Returns:
            The reduced text.
        """
        pass
