import logging
import sys
from typing import Any

from src.config.settings import settings

_loggers: list[logging.Logger] = []


class TrackerLogHandler(logging.Handler):
    """Custom logging handler that writes to a file and feeds log messages
    to a pipeline tracker's display buffer.
    """

    def __init__(self, tracker: Any, file_handler: logging.FileHandler | None = None):
        super().__init__()
        self.tracker = tracker
        self.file_handler = file_handler

    def emit(self, record: logging.LogRecord) -> None:
        if self.file_handler:
            self.file_handler.emit(record)
        try:
            msg = record.getMessage()
            self.tracker.add_log(msg, record.levelname)
        except Exception:
            pass


def configure_tracker_logging(
    tracker: Any, log_file_path: str = "output/pipeline.log"
) -> None:
    """Redirects all logger outputs to the pipeline progress tracker and a log file.

    Clears the standard console stdout StreamHandlers from all registered
    loggers and adds a TrackerLogHandler.
    """
    # Create directory for log file if it does not exist
    from pathlib import Path

    Path(log_file_path).parent.mkdir(parents=True, exist_ok=True)

    # Create the file handler
    file_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    file_handler = logging.FileHandler(log_file_path, mode="w", encoding="utf-8")
    file_handler.setFormatter(file_formatter)
    file_handler.setLevel(logging.DEBUG)

    # Create the tracker handler
    tracker_handler = TrackerLogHandler(tracker, file_handler)
    tracker_handler.setLevel(logging.INFO)

    # Reconfigure the root logger
    logging.root.setLevel(logging.DEBUG)
    for h in list(logging.root.handlers):
        logging.root.removeHandler(h)
    logging.root.addHandler(tracker_handler)

    # Reconfigure all registered loggers
    for logger in _loggers:
        for h in list(logger.handlers):
            logger.removeHandler(h)
        logger.addHandler(tracker_handler)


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

    _loggers.append(logger)
    return logger
