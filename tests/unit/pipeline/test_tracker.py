import logging
from pathlib import Path
from unittest.mock import MagicMock

from src.pipeline.tracker import PipelineTracker, StoryProgress
from src.utils.logger import configure_tracker_logging


def test_story_progress_initialization() -> None:
    progress = StoryProgress(123, "Test Title")
    assert progress.id == 123
    assert progress.title == "Test Title"
    assert progress.scrape_status == "Pending"
    assert progress.comments_status == "Pending"
    assert progress.summary_status == "Pending"
    assert progress.script_status == "Pending"
    assert progress.audio_status == "Pending"
    assert progress.compress_status == "Pending"
    assert progress.delivery_status == "Pending"


def test_tracker_set_stories() -> None:
    tracker = PipelineTracker(2)
    mock_stories = [
        MagicMock(id=1, title="Story 1"),
        MagicMock(id=2, title="Story 2"),
    ]
    tracker.set_stories(mock_stories)
    assert len(tracker.stories) == 2
    assert tracker.stories[1].title == "Story 1"
    assert tracker.stories[2].title == "Story 2"


def test_tracker_update_status() -> None:
    tracker = PipelineTracker(1)
    mock_story = MagicMock(id=1, title="Story 1")
    tracker.set_stories([mock_story])

    tracker.update_status(1, "scrape", "Scraped")
    assert tracker.stories[1].scrape_status == "Scraped"


def test_tracker_update_roundup_status() -> None:
    tracker = PipelineTracker(1)
    tracker.update_roundup_status("audio", "Done")
    assert tracker.roundup.audio_status == "Done"


def test_tracker_add_log() -> None:
    tracker = PipelineTracker(1)
    tracker.max_logs = 2

    tracker.add_log("Hello [world]", "INFO")
    assert len(tracker.logs) == 1
    # Check that markup brackets inside log messages are escaped
    assert "Hello \\[world]" in tracker.logs[0]

    tracker.add_log("Error message", "ERROR")
    tracker.add_log("Debug message", "DEBUG")
    assert len(tracker.logs) == 2  # truncated to max_logs
    assert "Error message" in tracker.logs[0]
    assert "Debug message" in tracker.logs[1]


def test_tracker_generate_layout_and_table() -> None:
    tracker = PipelineTracker(1)
    mock_story = MagicMock(id=1, title="Story 1")
    tracker.set_stories([mock_story])

    table = tracker.generate_table()
    assert table is not None

    layout = tracker.generate_layout()
    assert layout is not None


def test_configure_tracker_logging(tmp_path: Path) -> None:
    log_file = tmp_path / "test_pipeline.log"
    tracker = PipelineTracker(1)

    # Run log redirect setup
    configure_tracker_logging(tracker, str(log_file))

    # Log something to verify redirect
    test_logger = logging.getLogger("test_tracker_logger")
    test_logger.info("Test logging message to tracker")

    # Check that message reached tracker
    assert any("Test logging message to tracker" in log for log in tracker.logs)

    # Check that message reached the file
    assert log_file.exists()
    content = log_file.read_text()
    assert "Test logging message to tracker" in content
