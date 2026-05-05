from src.services.scriptwriter.text_processor import TextPreProcessor


def test_text_preprocessor_removes_bare_urls() -> None:
    """Test that bare URLs are removed."""
    input_text = "Check out https://google.com for more info."
    expected = "Check out  for more info."
    assert TextPreProcessor.process(input_text) == expected


def test_text_preprocessor_removes_markdown_links() -> None:
    """Test that markdown links are converted to their display text."""
    input_text = "Read the [full article](https://example.com/page) here."
    expected = "Read the full article here."
    assert TextPreProcessor.process(input_text) == expected


def test_text_preprocessor_handles_multiple_links() -> None:
    """Test handling multiple links of different types."""
    input_text = "Link 1: https://a.com, Link 2: [B](http://b.com)"
    expected = "Link 1: , Link 2: B"
    assert TextPreProcessor.process(input_text) == expected


def test_text_preprocessor_handles_no_links() -> None:
    """Test text with no links remains unchanged."""
    input_text = "Just some plain text."
    assert TextPreProcessor.process(input_text) == input_text
