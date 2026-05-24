import logging
import sys
from typing import Any

from src.config.settings import settings

_loggers: list[logging.Logger] = []
_active_tracker_handler: logging.Handler | None = None
_active_file_handler: logging.FileHandler | None = None


class TrackerLogHandler(logging.Handler):
    """Custom logging handler that feeds log messages to a pipeline tracker's
    display buffer.
    """

    def __init__(self, tracker: Any) -> None:
        super().__init__()
        self.tracker = tracker

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = record.getMessage()
            self.tracker.add_log(msg, record.levelname)
        except Exception:
            pass


def configure_tracker_logging(tracker: Any) -> None:
    """Redirects all console logger outputs to the pipeline progress tracker.

    Clears the standard console stdout StreamHandlers from all registered
    loggers and adds a TrackerLogHandler. Leaves any FileHandlers intact.
    """
    global _active_tracker_handler

    tracker_handler = TrackerLogHandler(tracker)
    tracker_handler.setLevel(logging.INFO)

    _active_tracker_handler = tracker_handler

    # Remove standard StreamHandlers (but not FileHandlers) from root logger
    for h in list(logging.root.handlers):
        if isinstance(h, logging.StreamHandler) and not isinstance(
            h, logging.FileHandler
        ):
            logging.root.removeHandler(h)
    logging.root.addHandler(tracker_handler)

    # Remove standard StreamHandlers (but not FileHandlers) from registered loggers
    for logger in _loggers:
        for h in list(logger.handlers):
            if isinstance(h, logging.StreamHandler) and not isinstance(
                h, logging.FileHandler
            ):
                logger.removeHandler(h)
        logger.addHandler(tracker_handler)


def configure_file_logging(
    log_file_path: str | None = None,
) -> None:
    """Adds a file handler to all registered loggers to save logs to a file,
    while keeping the standard console stdout output.
    """
    global _active_file_handler
    import datetime
    from pathlib import Path

    if log_file_path is None:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file_path = str(Path(settings.OUTPUT_DIR) / f"pipeline_{timestamp}.log")

    Path(log_file_path).parent.mkdir(parents=True, exist_ok=True)

    file_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    file_handler = logging.FileHandler(log_file_path, mode="w", encoding="utf-8")
    file_handler.setFormatter(file_formatter)
    file_handler.setLevel(logging.DEBUG)

    _active_file_handler = file_handler

    logging.root.addHandler(file_handler)

    for logger in _loggers:
        has_file_handler = any(
            isinstance(h, logging.FileHandler) for h in logger.handlers
        )
        if not has_file_handler:
            logger.addHandler(file_handler)


def get_active_log_file_path() -> str | None:
    """Returns the path to the active log file if configure_file_logging was run."""
    if _active_file_handler:
        return _active_file_handler.baseFilename
    return None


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

    # Prevent propagation to the root logger to avoid double logging
    logger.propagate = False

    if _active_tracker_handler:
        logger.addHandler(_active_tracker_handler)
    else:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(log_level)

        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        handler.setFormatter(formatter)

        logger.addHandler(handler)

    if _active_file_handler:
        logger.addHandler(_active_file_handler)

    _loggers.append(logger)
    return logger
