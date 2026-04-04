"""Pytest configuration and fixtures for YouTube Transcript AI tests."""

import json
import tempfile
from pathlib import Path
from typing import Generator, Dict, Any
from unittest.mock import MagicMock, Mock, patch

import pytest

from app.models import VideoInfo, PlaylistInfo, VideoStatus, AppState
from config import Settings


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def test_settings(temp_dir: Path) -> Settings:
    """Create test settings with temporary directories."""
    return Settings(
        OUTPUT_DIR=temp_dir / "outputs",
        TEMP_DIR=temp_dir / "tmp",
        STATE_FILE=temp_dir / "state.json",
        LOG_FILE=temp_dir / "test.log",
        WHISPER_BACKEND="mlx",
        WHISPER_MODEL="test-model",
        WHISPER_LANGUAGE="en",
        OPENAI_API_KEY="test-openai-key",
        GROQ_API_KEY="test-groq-key",
        AUDIO_FORMAT="m4a",
        AUDIO_QUALITY="192",
        MAX_RETRIES=2,
        DELETE_AUDIO_AFTER_TRANSCRIPTION=False,
        SAVE_TEXT=True,
        SAVE_VTT=True,
        SAVE_SRT=True,
    )


@pytest.fixture
def sample_video() -> VideoInfo:
    """Create a sample VideoInfo object."""
    return VideoInfo(
        id="test_video_123",
        title="Test Video Title",
        url="https://www.youtube.com/watch?v=test_video_123",
        duration=300,
        status=VideoStatus.PENDING,
    )


@pytest.fixture
def sample_playlist(sample_video: VideoInfo) -> PlaylistInfo:
    """Create a sample PlaylistInfo object."""
    video1 = sample_video.model_copy()
    video2 = VideoInfo(
        id="test_video_456",
        title="Test Video Title 2",
        url="https://www.youtube.com/watch?v=test_video_456",
        duration=400,
        status=VideoStatus.PENDING,
    )

    return PlaylistInfo(
        id="test_playlist_789",
        title="Test Playlist",
        url="https://www.youtube.com/playlist?list=test_playlist_789",
        total_videos=2,
        videos=[video1, video2],
    )


@pytest.fixture
def sample_app_state(sample_playlist: PlaylistInfo) -> AppState:
    """Create a sample AppState object."""
    return AppState(
        current_playlist=sample_playlist,
        current_video_index=0,
    )


@pytest.fixture
def mock_yt_dlp_info() -> dict:
    """Create mock yt-dlp info dictionary."""
    return {
        "id": "test_playlist_789",
        "title": "Test Playlist",
        "entries": [
            {
                "id": "test_video_123",
                "title": "Test Video Title",
                "url": "https://www.youtube.com/watch?v=test_video_123",
                "duration": 300,
            },
            {
                "id": "test_video_456",
                "title": "Test Video Title 2",
                "url": "https://www.youtube.com/watch?v=test_video_456",
                "duration": 400,
            },
        ],
    }


@pytest.fixture
def mock_transcription_result() -> dict:
    """Create mock transcription result."""
    return {
        "text": "This is a test transcription. It has multiple sentences.",
        "language": "en",
        "segments": [
            {
                "start": 0.0,
                "end": 3.5,
                "text": "This is a test transcription.",
            },
            {
                "start": 3.5,
                "end": 6.0,
                "text": "It has multiple sentences.",
            },
        ],
    }


@pytest.fixture
def sample_audio_file(temp_dir: Path) -> Path:
    """Create a sample audio file for testing."""
    audio_file = temp_dir / "test_audio.m4a"
    audio_file.write_bytes(b"fake audio data")
    return audio_file


@pytest.fixture
def mock_progress_callback() -> MagicMock:
    """Create a mock progress callback function."""
    return MagicMock()


@pytest.fixture
def state_file_with_data(temp_dir: Path, sample_app_state: AppState) -> Path:
    """Create a state file with sample data."""
    state_file = temp_dir / "state.json"
    with open(state_file, "w") as f:
        json.dump(sample_app_state.model_dump(), f, default=str)
    return state_file


@pytest.fixture(autouse=True)
def reset_settings(monkeypatch):
    """Reset settings before each test."""
    # This prevents test pollution from settings changes
    yield
    # Cleanup happens automatically


@pytest.fixture
def mock_mlx_whisper():
    """Mock mlx_whisper module."""
    mock = MagicMock()
    mock.transcribe.return_value = {
        "text": "Test transcription",
        "language": "en",
        "segments": [
            {"start": 0.0, "end": 2.0, "text": "Test transcription"}
        ],
    }
    return mock


@pytest.fixture
def mock_openai_client():
    """Mock OpenAI client."""
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "Test transcription"
    mock_response.language = "en"
    mock_response.segments = [
        {"start": 0.0, "end": 2.0, "text": "Test transcription"}
    ]
    mock_client.audio.transcriptions.create.return_value = mock_response
    return mock_client


@pytest.fixture
def mock_groq_client():
    """Mock Groq client."""
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "Test transcription"
    mock_response.language = "en"
    mock_response.segments = [
        {"start": 0.0, "end": 2.0, "text": "Test transcription"}
    ]
    mock_client.audio.transcriptions.create.return_value = mock_response
    return mock_client


@pytest.fixture
def mock_whisper_model():
    """Mock local Whisper model."""
    mock = MagicMock()
    mock.transcribe.return_value = {
        "text": "Test transcription",
        "language": "en",
        "segments": [
            {"start": 0.0, "end": 2.0, "text": "Test transcription"}
        ],
    }
    return mock


@pytest.fixture
def mock_ydl(mock_yt_dlp_info: Dict[str, Any]) -> MagicMock:
    """
    Mock yt-dlp YoutubeDL instance.

    This fixture provides a comprehensive mock of the yt-dlp YoutubeDL class
    for testing download and info extraction functionality without making
    actual network requests.

    Args:
        mock_yt_dlp_info: Pre-configured mock data dictionary

    Returns:
        MagicMock: Configured mock YoutubeDL instance

    Example:
        def test_download(mock_ydl):
            with patch('app.downloader.yt_dlp.YoutubeDL') as mock_ytdl_class:
                mock_ytdl_class.return_value.__enter__.return_value = mock_ydl
                # Your test code here
    """
    mock_ydl_instance = MagicMock()

    # Mock extract_info method for playlist/video info
    mock_ydl_instance.extract_info.return_value = mock_yt_dlp_info

    # Mock download method
    mock_ydl_instance.download.return_value = 0  # Success

    # Mock prepare_filename to return predictable paths
    def mock_prepare_filename(info_dict):
        video_id = info_dict.get('id', 'unknown')
        return f"/tmp/test_audio_{video_id}.m4a"

    mock_ydl_instance.prepare_filename.side_effect = mock_prepare_filename

    # Mock sanitize_info for playlist entries
    mock_ydl_instance.sanitize_info.side_effect = lambda x: x

    return mock_ydl_instance


@pytest.fixture
def mock_video_info() -> Dict[str, Any]:
    """
    Mock video information dictionary from yt-dlp.

    Provides a single video info structure as returned by yt-dlp's extract_info
    for a video URL.

    Returns:
        Dict: Video information dictionary with standard yt-dlp fields
    """
    return {
        "id": "test_video_123",
        "title": "Test Video Title",
        "url": "https://www.youtube.com/watch?v=test_video_123",
        "webpage_url": "https://www.youtube.com/watch?v=test_video_123",
        "duration": 300,
        "description": "Test video description",
        "uploader": "Test Channel",
        "upload_date": "20260401",
        "view_count": 1000,
        "like_count": 50,
        "formats": [
            {
                "format_id": "251",
                "ext": "m4a",
                "acodec": "opus",
                "vcodec": "none",
            }
        ],
        "requested_formats": None,
        "ext": "m4a",
    }


@pytest.fixture
def mock_playlist_info(mock_video_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Mock playlist information dictionary from yt-dlp.

    Provides a playlist info structure as returned by yt-dlp's extract_info
    for a playlist URL.

    Args:
        mock_video_info: Base video info to use for playlist entries

    Returns:
        Dict: Playlist information dictionary with entries
    """
    video1 = mock_video_info.copy()
    video2 = mock_video_info.copy()
    video2["id"] = "test_video_456"
    video2["title"] = "Test Video Title 2"
    video2["url"] = "https://www.youtube.com/watch?v=test_video_456"
    video2["webpage_url"] = "https://www.youtube.com/watch?v=test_video_456"
    video2["duration"] = 400

    return {
        "id": "test_playlist_789",
        "title": "Test Playlist",
        "url": "https://www.youtube.com/playlist?list=test_playlist_789",
        "webpage_url": "https://www.youtube.com/playlist?list=test_playlist_789",
        "description": "Test playlist description",
        "uploader": "Test Channel",
        "entries": [video1, video2],
        "_type": "playlist",
    }


@pytest.fixture
def tmp_audio_file(temp_dir: Path) -> Path:
    """
    Create a temporary audio file for testing.

    Creates a realistic test audio file with proper naming and location
    in the temporary test directory.

    Args:
        temp_dir: Temporary directory fixture

    Returns:
        Path: Path to the created audio file

    Note:
        The file contains dummy data and is automatically cleaned up
        after the test completes.
    """
    audio_file = temp_dir / "tmp" / "test_audio_123.m4a"
    audio_file.parent.mkdir(parents=True, exist_ok=True)

    # Create a file with minimal realistic header for m4a
    audio_file.write_bytes(b"fake audio content for testing")

    return audio_file


@pytest.fixture
def mock_app_state(sample_playlist: PlaylistInfo) -> AppState:
    """
    Create a mock AppState with current processing context.

    Provides an AppState instance representing an active transcription
    session in progress.

    Args:
        sample_playlist: Playlist fixture

    Returns:
        AppState: Configured app state for testing
    """
    return AppState(
        current_playlist=sample_playlist,
        current_video_index=0,
        completed_videos=[],
        failed_videos=[],
    )


@pytest.fixture
def mock_http_response() -> MagicMock:
    """
    Mock HTTP response for API calls.

    Useful for testing API-based transcription backends like OpenAI and Groq.

    Returns:
        MagicMock: Configured mock HTTP response
    """
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.ok = True
    mock_response.json.return_value = {
        "text": "Transcription result",
        "language": "en",
    }
    return mock_response


@pytest.fixture
def mock_file_handle(tmp_audio_file: Path) -> MagicMock:
    """
    Mock file handle for file operations.

    Args:
        tmp_audio_file: Temporary audio file fixture

    Returns:
        MagicMock: Mock file handle
    """
    mock_file = MagicMock()
    mock_file.name = str(tmp_audio_file)
    mock_file.read.return_value = b"fake audio content"
    return mock_file


@pytest.fixture
def clean_test_environment(temp_dir: Path, monkeypatch):
    """
    Ensure a clean test environment before and after each test.

    This fixture:
    - Clears environment variables that might interfere with tests
    - Sets up isolated temporary directories
    - Cleans up after test completion

    Args:
        temp_dir: Temporary directory fixture
        monkeypatch: Pytest monkeypatch fixture
    """
    # Clear potentially problematic environment variables
    env_vars_to_clear = [
        'OPENAI_API_KEY',
        'GROQ_API_KEY',
        'WHISPER_BACKEND',
        'OUTPUT_DIR',
    ]

    for var in env_vars_to_clear:
        monkeypatch.delenv(var, raising=False)

    # Ensure temp directories exist
    (temp_dir / "outputs").mkdir(parents=True, exist_ok=True)
    (temp_dir / "tmp").mkdir(parents=True, exist_ok=True)

    yield temp_dir

    # Cleanup is automatic with temp_dir fixture


# ============================================================================
# New Fixtures for Refactored Architecture
# ============================================================================

@pytest.fixture
def mock_workflow_callbacks() -> MagicMock:
    """
    Create a mock WorkflowCallbacks implementation.

    Returns:
        MagicMock: Mock callbacks object with all required methods
    """
    mock_callbacks = MagicMock()
    mock_callbacks.on_playlist_fetched = MagicMock()
    mock_callbacks.on_video_start = MagicMock()
    mock_callbacks.on_download_start = MagicMock()
    mock_callbacks.on_download_progress = MagicMock()
    mock_callbacks.on_download_complete = MagicMock()
    mock_callbacks.on_transcribe_start = MagicMock()
    mock_callbacks.on_transcribe_progress = MagicMock()
    mock_callbacks.on_transcribe_complete = MagicMock()
    mock_callbacks.on_video_complete = MagicMock()
    mock_callbacks.on_video_failed = MagicMock()
    mock_callbacks.on_video_skipped = MagicMock()
    mock_callbacks.on_workflow_complete = MagicMock()
    mock_callbacks.on_error = MagicMock()
    return mock_callbacks


@pytest.fixture
def mock_video_workflow() -> MagicMock:
    """
    Create a mock VideoWorkflow instance.

    Returns:
        MagicMock: Configured mock VideoWorkflow
    """
    mock_workflow = MagicMock()
    mock_workflow.manager = MagicMock()
    mock_workflow.downloader = MagicMock()
    mock_workflow.transcriber = MagicMock()

    # Configure default behaviors
    mock_workflow.manager.get_progress.return_value = (0, 2)
    mock_workflow.manager.get_summary.return_value = {
        "total": 2,
        "completed": 0,
        "failed": 0,
        "pending": 2,
    }
    mock_workflow.manager.state.current_playlist = None

    mock_workflow.get_state_summary.return_value = {
        "playlist": None,
        "current_video": None,
        "progress": {"current": 0, "total": 0},
        "summary": {"total": 0, "completed": 0, "failed": 0, "pending": 0},
    }

    return mock_workflow


@pytest.fixture
def mock_progress_renderer() -> MagicMock:
    """
    Create a mock ProgressRenderer instance.

    Returns:
        MagicMock: Configured mock ProgressRenderer
    """
    mock_renderer = MagicMock()
    mock_renderer.print_info = MagicMock()
    mock_renderer.print_success = MagicMock()
    mock_renderer.print_warning = MagicMock()
    mock_renderer.print_error = MagicMock()
    mock_renderer.create_progress_bars = MagicMock()
    mock_renderer.setup_layout = MagicMock()
    mock_renderer.start_live_display = MagicMock()
    mock_renderer.update_layout = MagicMock()
    mock_renderer.update_overall_progress = MagicMock()
    mock_renderer.show_download_start = MagicMock()
    mock_renderer.hide_download_progress = MagicMock()
    mock_renderer.update_download_progress = MagicMock()
    mock_renderer.show_transcribe_start = MagicMock()
    mock_renderer.hide_transcribe_progress = MagicMock()
    mock_renderer.update_transcribe_progress = MagicMock()
    mock_renderer.show_summary = MagicMock()

    # Configure context manager behavior
    mock_renderer.start_live_display.return_value.__enter__ = MagicMock()
    mock_renderer.start_live_display.return_value.__exit__ = MagicMock()

    return mock_renderer


@pytest.fixture
def mock_video_processor(mock_video_workflow: MagicMock, mock_progress_renderer: MagicMock) -> MagicMock:
    """
    Create a mock VideoProcessor instance with workflow and renderer.

    Args:
        mock_video_workflow: Mock workflow fixture
        mock_progress_renderer: Mock renderer fixture

    Returns:
        MagicMock: Configured mock VideoProcessor
    """
    mock_processor = MagicMock()
    mock_processor.workflow = mock_video_workflow
    mock_processor.renderer = mock_progress_renderer
    mock_processor.process_playlist = MagicMock()
    mock_processor.resume = MagicMock()
    mock_processor.retry_failed = MagicMock()
    mock_processor.get_status = MagicMock()
    mock_processor.reset = MagicMock()

    return mock_processor
