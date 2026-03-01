import logging
import sys

from src.config.settings import settings


def get_logger(name: str, level: str | None = None) -> logging.Logger:
    """Gets a logger configured with standard formatting and the
    application's log level.

    Args:
        name: The name of the logger (typically __name__).
        level: Optional log level to override the default application setting.
    """
    logger = logging.getLogger(name)

    # Avoid duplicate logs in case of multi-calls
    if logger.handlers:
        return logger

    log_level_str = level or settings.LOG_LEVEL
    log_level = getattr(logging, log_level_str.upper(), logging.INFO)

    logger.setLevel(log_level)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    handler.setFormatter(formatter)

    logger.addHandler(handler)

    # Prevent propagation to the root logger to avoid double logging
    logger.propagate = False

    return logger
