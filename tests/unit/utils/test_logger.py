import logging
from unittest.mock import MagicMock, patch

from src.utils.logger import get_logger


def test_get_logger_creates_logger() -> None:
    # Setup
    logger_name = "test_logger"

    # Execute
    logger = get_logger(logger_name)

    # Assert
    assert isinstance(logger, logging.Logger)
    assert logger.name == logger_name


def test_get_logger_adds_handler() -> None:
    # Setup
    logger_name = "test_logger_handler"

    # Execute
    logger = get_logger(logger_name)

    # Assert
    assert len(logger.handlers) == 1
    assert isinstance(logger.handlers[0], logging.StreamHandler)


@patch("src.utils.logger.settings")
def test_get_logger_uses_settings_log_level(mock_settings: MagicMock) -> None:
    # Setup
    mock_settings.LOG_LEVEL = "DEBUG"
    logger_name = "test_logger_level"

    # Execute
    logger = get_logger(logger_name)

    # Assert
    assert logger.level == logging.DEBUG
    assert logger.handlers[0].level == logging.DEBUG


def test_get_logger_allows_level_override() -> None:
    # Setup
    logger_name = "test_logger_override"

    # Execute
    logger = get_logger(logger_name, level="WARNING")

    # Assert
    assert logger.level == logging.WARNING
    assert logger.handlers[0].level == logging.WARNING


def test_get_logger_does_not_add_duplicate_handlers() -> None:
    # Setup
    logger_name = "test_duplicate_handlers"

    # Execute
    logger1 = get_logger(logger_name)
    logger2 = get_logger(logger_name)

    # Assert
    assert logger1 is logger2
    assert len(logger1.handlers) == 1


def test_get_logger_disables_propagation() -> None:
    logger = get_logger("test_propagate")
    assert logger.propagate is False
