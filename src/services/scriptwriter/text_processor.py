import re


class TextPreProcessor:
    """Processor for applying various text cleaning and transformation steps."""

    @staticmethod
    def _remove_urls(text: str) -> str:
        """Removes HTTP/HTTPS URLs from text while preserving markdown link text."""
        # 1. Remove URLs themselves (handles bare and markdown URLs)
        # Using a regex that doesn't consume the closing parenthesis or
        # common delimiters (including trailing periods)
        text = re.sub(r"https?://[^\s\)\],]+(?<!\.)", "", text)

        # 2. Cleanup Markdown link syntax: [text]() -> text
        return re.sub(r"\[([^\]]+)\]\(\)", r"\1", text)

    @classmethod
    def process(cls, text: str) -> str:
        """Applies all preprocessing features to the input text.

        Args:
            text: The raw input text.

        Returns:
            The preprocessed text.
        """
        # Apply all private processing steps
        return cls._remove_urls(text)
