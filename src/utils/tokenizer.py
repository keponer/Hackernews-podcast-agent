"""Tokenizer utility for counting and truncating tokens using tiktoken."""

import tiktoken


def count_tokens(text: str, encoding_name: str = "cl100k_base") -> int:
    """Returns the number of tokens in a text string.

    Args:
        text: The text to count tokens for.
        encoding_name: The tiktoken encoding to use (default: "cl100k_base").

    Returns:
        The number of tokens.
    """
    encoding = tiktoken.get_encoding(encoding_name)
    return len(encoding.encode(text))


def truncate_to_tokens(
    text: str, max_tokens: int, encoding_name: str = "cl100k_base"
) -> str:
    """Truncates a text string to a maximum number of tokens.

    Args:
        text: The text to truncate.
        max_tokens: The maximum number of tokens allowed.
        encoding_name: The tiktoken encoding to use.

    Returns:
        The truncated text string.
    """
    encoding = tiktoken.get_encoding(encoding_name)
    tokens = encoding.encode(text)

    if len(tokens) <= max_tokens:
        return text

    truncated_tokens = tokens[:max_tokens]
    return encoding.decode(truncated_tokens)
