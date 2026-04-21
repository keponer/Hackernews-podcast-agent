from src.services.summarizer.strategies.base import ReductionStrategy
from src.services.summarizer.strategies.truncate import TruncationReductionStrategy


def get_reduction_strategy(strategy_name: str) -> ReductionStrategy:
    """Returns a reduction strategy instance based on the strategy name.

    Args:
        strategy_name: The name of the strategy ("truncate").

    Returns:
        An instance of ReductionStrategy.

    Raises:
        ValueError: If the strategy name is unknown.
    """
    strategies = {
        "truncate": TruncationReductionStrategy(),
    }

    if strategy_name not in strategies:
        raise ValueError(
            f"Unknown reduction strategy: '{strategy_name}'. "
            f"Supported strategies: {list(strategies.keys())}"
        )

    return strategies[strategy_name]
