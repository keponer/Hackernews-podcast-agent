from src.utils.tokenizer import count_tokens, truncate_to_tokens


def test_count_tokens() -> None:
    text = "Hello, world!"
    # "Hello" + "," + " world" + "!"
    # Using cl100k_base, this is usually 4 tokens
    count = count_tokens(text)
    assert count > 0
    assert isinstance(count, int)


def test_truncate_to_tokens() -> None:
    text = "This is a sentence that will be truncated."
    encoding_name = "cl100k_base"
    full_count = count_tokens(text, encoding_name)

    # Truncate to a smaller size
    max_tokens = full_count - 2
    truncated_text = truncate_to_tokens(text, max_tokens, encoding_name)

    truncated_count = count_tokens(truncated_text, encoding_name)
    assert truncated_count == max_tokens
    assert truncated_text in text


def test_truncate_to_tokens_no_op() -> None:
    text = "Short text"
    max_tokens = 100
    truncated_text = truncate_to_tokens(text, max_tokens)
    assert truncated_text == text
