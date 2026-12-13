from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.pipeline.models import GeneratedScripts
from src.pipeline.orchestrator import run_weekly_pipeline
from src.services.audio_converter.models import CompressedAudio
from src.services.scriptwriter.models import RoundupScript
from src.services.tts.models import AudioFile
from src.utils.cache import cache


@pytest.fixture(autouse=True)
def setup_cache() -> None:
    """Set up cache in-memory database."""
    cache.db_path = ":memory:"
    cache.conn = None
    cache._init_db()
    cache.clear()


@pytest.mark.asyncio
@patch("src.pipeline.orchestrator.collect_content")
@patch("src.pipeline.orchestrator.generate_podcasts")
@patch("src.pipeline.orchestrator.generate_audio")
@patch("src.pipeline.orchestrator.compress_audio_files")
@patch("src.pipeline.orchestrator.deliver_episodes", new_callable=AsyncMock)
async def test_run_weekly_pipeline_fresh_run(
    mock_deliver: AsyncMock,
    mock_compress: MagicMock,
    mock_audio: MagicMock,
    mock_podcasts: MagicMock,
    mock_collect: MagicMock,
    tmp_path: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Arrange
    monkeypatch.setattr("src.config.settings.settings.OUTPUT_DIR", str(tmp_path))

    # Mock return values
    mock_story = MagicMock()
    mock_story.id = 123
    mock_content = MagicMock()
    mock_content.story = mock_story
    mock_collect.return_value = [mock_content]

    mock_roundup = RoundupScript(dialogue=[])
    mock_scripts = GeneratedScripts(
        story_scripts=[], roundup_script=mock_roundup, story_summaries={}
    )
    mock_podcasts.return_value = mock_scripts

    mock_audio_file = AudioFile(
        story_id=123, title="Title", audio_bytes=b"wav", filename="001.wav"
    )
    mock_audio.return_value = [mock_audio_file]

    mock_compressed = CompressedAudio(
        story_id=123,
        title="Title",
        audio_bytes=b"mp3",
        filename="001.mp3",
        bitrate="192k",
    )
    mock_compress.return_value = [mock_compressed]

    # Act: Run fresh pipeline
    results = await run_weekly_pipeline(story_count=1, resume=False)

    # Assert
    assert len(results) == 1
    mock_collect.assert_called_once_with(story_count=1, story_ids=None, tracker=None)

    # Retrieve created session from cache
    import datetime

    year, week, _ = datetime.datetime.now().isocalendar()
    session_id = f"podcast_{week}_{year}_0"

    assert cache.session_exists(session_id)
    session = cache.get_latest_session(week, year)
    assert session is not None
    assert session["session_id"] == session_id
    assert session["story_ids"] == [123]
    assert session["status"] == "completed"  # Completed at the end of execution

    # Verify deliver_episodes called with session_id
    mock_deliver.assert_called_once_with(
        compressed_files=[mock_compressed],
        content_data=[mock_content],
        story_summaries={},
        tracker=None,
        session_id=session_id,
    )


@pytest.mark.asyncio
@patch("src.pipeline.orchestrator.collect_content")
@patch("src.pipeline.orchestrator.generate_podcasts")
@patch("src.pipeline.orchestrator.generate_audio")
@patch("src.pipeline.orchestrator.compress_audio_files")
@patch("src.pipeline.orchestrator.deliver_episodes", new_callable=AsyncMock)
async def test_run_weekly_pipeline_resume_run(
    mock_deliver: AsyncMock,  # noqa: ARG001 - injected by @patch
    mock_compress: MagicMock,  # noqa: ARG001 - injected by @patch
    mock_audio: MagicMock,
    mock_podcasts: MagicMock,
    mock_collect: MagicMock,
    tmp_path: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Arrange
    monkeypatch.setattr("src.config.settings.settings.OUTPUT_DIR", str(tmp_path))

    import datetime

    year, week, _ = datetime.datetime.now().isocalendar()
    session_id = f"podcast_{week}_{year}_5"

    # Pre-populate session in cache
    cache.set_session(session_id, week, year, [456, 789], "started")

    # Mock return values
    mock_story1 = MagicMock()
    mock_story1.id = 456
    mock_story2 = MagicMock()
    mock_story2.id = 789

    mock_content1 = MagicMock()
    mock_content1.story = mock_story1
    mock_content2 = MagicMock()
    mock_content2.story = mock_story2

    mock_collect.return_value = [mock_content1, mock_content2]

    mock_roundup = RoundupScript(dialogue=[])
    mock_scripts = GeneratedScripts(
        story_scripts=[], roundup_script=mock_roundup, story_summaries={}
    )
    mock_podcasts.return_value = mock_scripts

    mock_audio.return_value = []  # No audios generated in this mock to keep simple

    # Act: Resume run
    await run_weekly_pipeline(story_count=2, resume=True)

    # Assert
    # It should pass pre-cached story IDs to collect_content
    mock_collect.assert_called_once_with(
        story_count=2, story_ids=[456, 789], tracker=None
    )

    # Session status should now be marked completed
    session = cache.get_latest_session(week, year)
    assert session is not None
    assert session["session_id"] == session_id
    assert session["status"] == "completed"
