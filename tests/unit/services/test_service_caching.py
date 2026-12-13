from unittest.mock import MagicMock, patch

from src.services.audio_converter.models import CompressedAudio
from src.services.audio_converter.service import compress_audio
from src.services.hackernews.models import Comment, Story
from src.services.hackernews.service import fetch_comments, fetch_story
from src.services.scraper.models import ArticleContent
from src.services.scraper.service import scrape_article
from src.services.scriptwriter.models import DialogueTurn, PodcastScript, RoundupScript
from src.services.scriptwriter.service import (
    generate_roundup_script,
    generate_story_script,
)
from src.services.summarizer.models import ArticleSummary, CommentsSummary
from src.services.summarizer.service import summarize_article, summarize_comments
from src.services.tts.models import AudioFile
from src.services.tts.service import generate_roundup_audio, generate_story_audio


@patch("src.services.scraper.service.get_client")
def test_scrape_article_caching(mock_get_client: MagicMock) -> None:
    # Arrange
    mock_client = MagicMock()
    mock_article = ArticleContent(
        url="https://example.com/caching-test",
        title="Test Caching",
        text="Unique article text content",
    )
    mock_client.scrape.return_value = mock_article
    mock_get_client.return_value = mock_client

    # Act 1: First call should miss cache and call client
    result1 = scrape_article("https://example.com/caching-test")

    # Assert 1
    mock_client.scrape.assert_called_once_with("https://example.com/caching-test")
    assert result1 == mock_article

    # Reset mock to verify it doesn't get called again
    mock_client.scrape.reset_mock()

    # Act 2: Second call should hit cache and NOT call client
    result2 = scrape_article("https://example.com/caching-test")

    # Assert 2
    mock_client.scrape.assert_not_called()
    assert result2 == mock_article


@patch("src.services.hackernews.service.get_client")
def test_hn_service_caching(mock_get_client: MagicMock) -> None:
    # Arrange
    mock_client = MagicMock()
    mock_story = Story(
        id=9999,
        title="Cached Story",
        by="author",
        score=100,
        descendants=0,
        type="story",
    )
    mock_comments = [Comment(id=1, by="user", text="comment text", parent=9999)]

    mock_client.fetch_story.return_value = mock_story
    mock_client.fetch_comments.return_value = mock_comments
    mock_get_client.return_value = mock_client

    # Act 1: First calls should call client
    story1 = fetch_story(9999)
    comments1 = fetch_comments(9999, max_depth=3)

    # Assert 1
    mock_client.fetch_story.assert_called_once_with(9999)
    mock_client.fetch_comments.assert_called_once_with(9999, 3)
    assert story1 == mock_story
    assert comments1 == mock_comments

    # Reset mock
    mock_client.fetch_story.reset_mock()
    mock_client.fetch_comments.reset_mock()

    # Act 2: Second calls should hit cache
    story2 = fetch_story(9999)
    comments2 = fetch_comments(9999, max_depth=3)

    # Assert 2
    mock_client.fetch_story.assert_not_called()
    mock_client.fetch_comments.assert_not_called()
    assert story2 == mock_story
    assert comments2 == mock_comments


@patch("src.services.summarizer.service.get_client")
def test_summarizer_service_caching(mock_get_client: MagicMock) -> None:
    # Arrange
    mock_client = MagicMock()
    mock_art_sum = ArticleSummary(
        title="Title", hook="Hook", key_points=["Point"], summary="Summary"
    )
    mock_comm_sum = CommentsSummary(
        story_id=1,
        total_comments_analyzed=1,
        key_insights=["Insight"],
        notable_perspectives=[],
        summary="Summary",
    )
    mock_client.summarize_article.return_value = mock_art_sum
    mock_client.summarize_comments.return_value = mock_comm_sum
    mock_get_client.return_value = mock_client

    text = "Detailed text to summarize"
    comments_text = "Some comments text"

    # Act 1: First calls should call client
    sum1 = summarize_article("Title", text, story_id=1)
    csum1 = summarize_comments(1, comments_text)

    # Assert 1
    mock_client.summarize_article.assert_called_once_with(
        "Title", text, story_id=1, tracker=None
    )
    mock_client.summarize_comments.assert_called_once_with(
        1, comments_text, tracker=None
    )
    assert sum1 == mock_art_sum
    assert csum1 == mock_comm_sum

    # Reset mock
    mock_client.summarize_article.reset_mock()
    mock_client.summarize_comments.reset_mock()

    # Act 2: Second calls should hit cache
    sum2 = summarize_article("Title", text, story_id=1)
    csum2 = summarize_comments(1, comments_text)

    # Assert 2
    mock_client.summarize_article.assert_not_called()
    mock_client.summarize_comments.assert_not_called()
    assert sum2 == mock_art_sum
    assert csum2 == mock_comm_sum


@patch("src.services.scriptwriter.service.get_client")
def test_scriptwriter_service_caching(mock_get_client: MagicMock) -> None:
    # Arrange
    mock_client = MagicMock()
    turns = [DialogueTurn(speaker="Alice", text="Hello", pause_ms=700)]
    mock_story_script = PodcastScript(story_id=1, title="Title", dialogue=turns)
    mock_roundup_script = RoundupScript(dialogue=turns)

    mock_client.generate_story_script.return_value = mock_story_script
    mock_client.generate_roundup_script.return_value = mock_roundup_script
    mock_get_client.return_value = mock_client

    art_sum = ArticleSummary(title="T", hook="H", key_points=["P"], summary="S")
    comm_sum = CommentsSummary(
        story_id=1,
        total_comments_analyzed=1,
        key_insights=["I"],
        notable_perspectives=[],
        summary="S",
    )

    # Act 1: First calls should call client
    script1 = generate_story_script(1, art_sum, comm_sum)
    roundup1 = generate_roundup_script([script1])

    # Assert 1
    mock_client.generate_story_script.assert_called_once_with(
        1, art_sum, comm_sum, tracker=None
    )
    mock_client.generate_roundup_script.assert_called_once_with([script1], tracker=None)
    assert script1 == mock_story_script
    assert roundup1 == mock_roundup_script

    # Reset mock
    mock_client.generate_story_script.reset_mock()
    mock_client.generate_roundup_script.reset_mock()

    # Act 2: Second calls should hit cache
    script2 = generate_story_script(1, art_sum, comm_sum)
    roundup2 = generate_roundup_script([script1])

    # Assert 2
    mock_client.generate_story_script.assert_not_called()
    mock_client.generate_roundup_script.assert_not_called()
    assert script2 == mock_story_script
    assert roundup2 == mock_roundup_script


@patch("src.services.tts.service.get_client")
def test_tts_service_caching(mock_get_client: MagicMock) -> None:
    # Arrange
    mock_client = MagicMock()
    mock_audio = AudioFile(
        story_id=1, title="Title", audio_bytes=b"wavbytes", filename="001.wav"
    )
    mock_client.generate_audio.return_value = mock_audio
    mock_get_client.return_value = mock_client

    turns = [DialogueTurn(speaker="Alice", text="Hello", pause_ms=700)]
    story_script = PodcastScript(story_id=1, title="Title", dialogue=turns)
    roundup_script = RoundupScript(dialogue=turns)

    # Act 1: First calls should call client
    audio1 = generate_story_audio(story_script)
    roundup_audio1 = generate_roundup_audio(roundup_script)

    # Assert 1
    mock_client.generate_audio.assert_any_call(story_script, title="Title")
    mock_client.generate_audio.assert_any_call(roundup_script, title="Weekly Roundup")
    assert audio1 == mock_audio
    assert roundup_audio1 == mock_audio

    # Reset mock
    mock_client.generate_audio.reset_mock()

    # Act 2: Second calls should hit cache
    audio2 = generate_story_audio(story_script)
    roundup_audio2 = generate_roundup_audio(roundup_script)

    # Assert 2
    mock_client.generate_audio.assert_not_called()
    assert audio2 == mock_audio
    assert roundup_audio2 == mock_audio


@patch("src.services.audio_converter.service.get_client")
def test_audio_converter_caching(mock_get_client: MagicMock) -> None:
    # Arrange
    mock_client = MagicMock()
    mock_compressed = CompressedAudio(
        story_id=1,
        title="Title",
        audio_bytes=b"mp3bytes",
        filename="001.mp3",
        format="mp3",
        bitrate="192k",
    )
    mock_client.compress.return_value = mock_compressed
    mock_get_client.return_value = mock_client

    audio_file = AudioFile(
        story_id=1, title="Title", audio_bytes=b"wavbytes", filename="001.wav"
    )

    # Act 1: First call
    comp1 = compress_audio(audio_file)

    # Assert 1
    mock_client.compress.assert_called_once_with(audio_file)
    assert comp1 == mock_compressed

    # Reset mock
    mock_client.compress.reset_mock()

    # Act 2: Second call
    comp2 = compress_audio(audio_file)

    # Assert 2
    mock_client.compress.assert_not_called()
    assert comp2 == mock_compressed
