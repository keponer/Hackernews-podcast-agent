import pytest

from src.services.summarizer.strategies.factory import get_reduction_strategy
from src.services.summarizer.strategies.truncate import TruncationReductionStrategy


def test_truncation_strategy_no_reduction() -> None:
    strategy = TruncationReductionStrategy()
    text = "This is short"
    # "This is short" is roughly 3 tokens in cl100k_base
    result = strategy.reduce(text, max_tokens=10)
    assert result == text


def test_truncation_strategy_with_reduction() -> None:
    strategy = TruncationReductionStrategy()
    text = (
        "This is a longer sentence that will definitely be truncated "
        "if we set the limit low."
    )
    max_tokens = 5
    result = strategy.reduce(text, max_tokens=max_tokens)

    from src.utils.tokenizer import count_tokens

    assert count_tokens(result) == max_tokens
    assert result in text


def test_factory_get_truncate() -> None:
    strategy = get_reduction_strategy("truncate")
    assert isinstance(strategy, TruncationReductionStrategy)


def test_factory_invalid_strategy() -> None:
    with pytest.raises(ValueError, match="Unknown reduction strategy"):
        get_reduction_strategy("invalid_strategy_name")
