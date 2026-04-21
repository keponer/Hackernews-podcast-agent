from src.services.summarizer.strategies.base import ReductionStrategy
from src.utils.logger import get_logger
from src.utils.tokenizer import count_tokens, truncate_to_tokens

logger = get_logger(__name__)


class TruncationReductionStrategy(ReductionStrategy):
    """Reduction strategy that truncates text to fit within token limits."""

    def reduce(self, text: str, max_tokens: int) -> str:
        """Truncates text if it exceeds the token limit.

        Args:
            text: The original text.
            max_tokens: The maximum number of tokens allowed.

        Returns:
            Truncated text if necessary, otherwise the original text.
        """
        current_tokens = count_tokens(text)

        if current_tokens <= max_tokens:
            return text

        logger.info(
            "Text exceeds token limit (%d > %d). Applying truncation strategy.",
            current_tokens,
            max_tokens,
        )

        reduced_text = truncate_to_tokens(text, max_tokens)
        new_tokens = count_tokens(reduced_text)

        logger.info("Text reduced via truncation. New token count: %d", new_tokens)

        return reduced_text
