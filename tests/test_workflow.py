"""Tests for VideoWorkflow business logic."""

import pytest
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch, call

from app.workflow import VideoWorkflow, WorkflowCallbacks
from app.models import VideoInfo, VideoStatus, PlaylistInfo
from app.downloader import VideoDownloader
from app.transcriber import Transcriber
from app.playlist import PlaylistManager


@pytest.fixture
def mock_downloader():
    """Create a mock VideoDownloader."""
    downloader = Mock(spec=VideoDownloader)
    return downloader


@pytest.fixture
def mock_transcriber():
    """Create a mock Transcriber."""
    transcriber = Mock(spec=Transcriber)
    return transcriber


@pytest.fixture
def mock_manager():
    """Create a mock PlaylistManager."""
    manager = Mock(spec=PlaylistManager)
    manager.state = Mock()
    manager.state.current_playlist = None
    manager.state.current_video_index = 0
    return manager


@pytest.fixture
def mock_callbacks():
    """Create a mock WorkflowCallbacks."""
    callbacks = Mock(spec=WorkflowCallbacks)
    return callbacks


@pytest.fixture
def sample_video():
    """Create a sample VideoInfo."""
    return VideoInfo(
        id="test123",
        title="Test Video",
        url="https://youtube.com/watch?v=test123",
        duration=300,
        status=VideoStatus.PENDING,
    )


@pytest.fixture
def sample_playlist(sample_video):
    """Create a sample PlaylistInfo."""
    return PlaylistInfo(
        id="playlist123",
        title="Test Playlist",
        url="https://youtube.com/playlist?list=playlist123",
        total_videos=2,
        videos=[sample_video, sample_video],
    )


@pytest.fixture
def workflow(mock_downloader, mock_transcriber, mock_manager):
    """Create a VideoWorkflow with mocked dependencies."""
    return VideoWorkflow(
        downloader=mock_downloader,
        transcriber=mock_transcriber,
        manager=mock_manager,
    )


class TestVideoWorkflowInitialization:
    """Test VideoWorkflow initialization."""

    def test_init_with_dependencies(self, mock_downloader, mock_transcriber, mock_manager):
        """Test initialization with provided dependencies."""
        workflow = VideoWorkflow(
            downloader=mock_downloader,
            transcriber=mock_transcriber,
            manager=mock_manager,
        )
        assert workflow.downloader is mock_downloader
        assert workflow.transcriber is mock_transcriber
        assert workflow.manager is mock_manager

    def test_init_with_defaults(self):
        """Test initialization with default dependencies."""
        with patch("app.workflow.VideoDownloader") as mock_dl, \
             patch("app.workflow.Transcriber") as mock_tr, \
             patch("app.workflow.PlaylistManager") as mock_mgr:
            workflow = VideoWorkflow()
            mock_dl.assert_called_once()
            mock_tr.assert_called_once()
            mock_mgr.assert_called_once()


class TestProcessPlaylist:
    """Test process_playlist method."""

    def test_process_playlist_success(
        self, workflow, mock_downloader, mock_manager, mock_callbacks, sample_playlist
    ):
        """Test successful playlist processing."""
        # Setup mocks
        mock_downloader.get_playlist_info.return_value = sample_playlist
        mock_manager.is_complete.return_value = True
        mock_manager.get_summary.return_value = {
            "total": 2,
            "completed": 2,
            "failed": 0,
            "pending": 0,
        }

        # Execute
        workflow.process_playlist("https://youtube.com/playlist?list=test", mock_callbacks)

        # Verify
        mock_downloader.get_playlist_info.assert_called_once()
        mock_callbacks.on_playlist_fetched.assert_called_once_with(sample_playlist)
        assert mock_manager.state.current_playlist == sample_playlist
        assert mock_manager.state.current_video_index == 0
        mock_manager.save_state.assert_called()
        mock_callbacks.on_workflow_complete.assert_called_once()

    def test_process_playlist_error(
        self, workflow, mock_downloader, mock_callbacks
    ):
        """Test playlist processing with error."""
        # Setup mocks
        mock_downloader.get_playlist_info.side_effect = Exception("Network error")

        # Execute and verify exception
        with pytest.raises(Exception, match="Network error"):
            workflow.process_playlist("https://youtube.com/playlist?list=test", mock_callbacks)

        mock_callbacks.on_error.assert_called_once()


class TestResumeWorkflow:
    """Test resume method."""

    def test_resume_with_no_playlist(self, workflow, mock_manager, mock_callbacks):
        """Test resume when no playlist exists."""
        mock_manager.state.current_playlist = None

        result = workflow.resume(mock_callbacks)

        assert result is False
        mock_callbacks.on_workflow_complete.assert_not_called()

    def test_resume_with_playlist(
        self, workflow, mock_manager, mock_callbacks, sample_playlist
    ):
        """Test resume with existing playlist."""
        mock_manager.state.current_playlist = sample_playlist
        mock_manager.is_complete.return_value = True
        mock_manager.get_summary.return_value = {
            "total": 2,
            "completed": 2,
            "failed": 0,
            "pending": 0,
        }

        result = workflow.resume(mock_callbacks)

        assert result is True
        mock_callbacks.on_workflow_complete.assert_called_once()


class TestRetryFailed:
    """Test retry_failed method."""

    def test_retry_failed_no_playlist(self, workflow, mock_manager, mock_callbacks):
        """Test retry_failed when no playlist exists."""
        mock_manager.state.current_playlist = None

        result = workflow.retry_failed(mock_callbacks)

        assert result == 0

    def test_retry_failed_no_failures(
        self, workflow, mock_manager, mock_callbacks, sample_playlist
    ):
        """Test retry_failed when no failures exist."""
        for video in sample_playlist.videos:
            video.status = VideoStatus.COMPLETED

        mock_manager.state.current_playlist = sample_playlist

        result = workflow.retry_failed(mock_callbacks)

        assert result == 0

    def test_retry_failed_with_failures(
        self, workflow, mock_manager, mock_callbacks, sample_playlist
    ):
        """Test retry_failed with actual failures."""
        # Setup failed videos
        sample_playlist.videos[0].status = VideoStatus.FAILED
        sample_playlist.videos[0].error = "Some error"
        sample_playlist.videos[0].retry_count = 2

        mock_manager.state.current_playlist = sample_playlist
        mock_manager.is_complete.return_value = True
        mock_manager.get_summary.return_value = {
            "total": 2,
            "completed": 1,
            "failed": 0,
            "pending": 1,
        }

        result = workflow.retry_failed(mock_callbacks)

        assert result == 1
        assert sample_playlist.videos[0].status == VideoStatus.PENDING
        assert sample_playlist.videos[0].error is None
        assert sample_playlist.videos[0].retry_count == 0
        mock_manager.save_state.assert_called()


class TestProcessSingleVideo:
    """Test _process_single_video method."""

    @patch("app.workflow.settings")
    def test_process_single_video_success(
        self,
        mock_settings,
        workflow,
        mock_downloader,
        mock_transcriber,
        mock_manager,
        mock_callbacks,
        sample_video,
        tmp_path,
    ):
        """Test successful single video processing."""
        # Setup
        mock_settings.DELETE_AUDIO_AFTER_TRANSCRIPTION = False
        audio_path = tmp_path / "audio.m4a"
        audio_path.touch()
        transcript_path = tmp_path / "transcript"

        mock_downloader.download_audio.return_value = audio_path
        mock_transcriber.transcribe.return_value = transcript_path

        # Execute
        workflow._process_single_video(sample_video, mock_callbacks)

        # Verify download callbacks
        mock_callbacks.on_download_start.assert_called_once_with(sample_video)
        mock_downloader.download_audio.assert_called_once()
        mock_callbacks.on_download_complete.assert_called_once_with(sample_video, audio_path)

        # Verify transcribe callbacks
        mock_callbacks.on_transcribe_start.assert_called_once_with(sample_video)
        mock_transcriber.transcribe.assert_called_once()
        mock_callbacks.on_transcribe_complete.assert_called_once_with(
            sample_video, transcript_path
        )

        # Verify state updates
        mock_manager.mark_video_status.assert_any_call(VideoStatus.DOWNLOADING)
        mock_manager.mark_video_status.assert_any_call(VideoStatus.TRANSCRIBING)
        mock_manager.mark_video_completed.assert_called_once_with(transcript_path)

        # Verify audio file not deleted
        assert audio_path.exists()

    @patch("app.workflow.settings")
    def test_process_single_video_with_audio_cleanup(
        self,
        mock_settings,
        workflow,
        mock_downloader,
        mock_transcriber,
        mock_manager,
        mock_callbacks,
        sample_video,
        tmp_path,
    ):
        """Test video processing with audio cleanup."""
        # Setup
        mock_settings.DELETE_AUDIO_AFTER_TRANSCRIPTION = True
        audio_path = tmp_path / "audio.m4a"
        audio_path.touch()
        transcript_path = tmp_path / "transcript"

        mock_downloader.download_audio.return_value = audio_path
        mock_transcriber.transcribe.return_value = transcript_path

        # Execute
        workflow._process_single_video(sample_video, mock_callbacks)

        # Verify audio file deleted
        assert not audio_path.exists()

    def test_process_single_video_download_error(
        self, workflow, mock_downloader, mock_manager, mock_callbacks, sample_video
    ):
        """Test video processing with download error."""
        # Setup
        mock_downloader.download_audio.side_effect = Exception("Download failed")

        # Execute and verify exception
        with pytest.raises(Exception, match="Download failed"):
            workflow._process_single_video(sample_video, mock_callbacks)

        mock_callbacks.on_download_start.assert_called_once()
        mock_callbacks.on_transcribe_start.assert_not_called()


class TestProcessVideos:
    """Test _process_videos method."""

    def test_process_videos_already_complete(
        self, workflow, mock_manager, mock_callbacks
    ):
        """Test processing when already complete."""
        mock_manager.is_complete.return_value = True
        mock_manager.get_summary.return_value = {
            "total": 2,
            "completed": 2,
            "failed": 0,
            "pending": 0,
        }

        workflow._process_videos(mock_callbacks)

        mock_callbacks.on_workflow_complete.assert_called_once()
        mock_manager.get_current_video.assert_not_called()

    def test_process_videos_skip_completed(
        self, workflow, mock_manager, mock_callbacks, sample_video
    ):
        """Test skipping already completed videos."""
        sample_video.status = VideoStatus.COMPLETED

        mock_manager.is_complete.side_effect = [False, True]
        mock_manager.get_current_video.return_value = sample_video
        mock_manager.get_progress.return_value = (0, 1)
        mock_manager.get_summary.return_value = {
            "total": 1,
            "completed": 1,
            "failed": 0,
            "pending": 0,
        }

        workflow._process_videos(mock_callbacks)

        mock_callbacks.on_video_skipped.assert_called_once_with(
            sample_video, "Already completed"
        )
        mock_manager.move_to_next_video.assert_called_once()

    @patch("app.workflow.settings")
    def test_process_videos_skip_failed_no_retries(
        self, mock_settings, workflow, mock_manager, mock_callbacks, sample_video
    ):
        """Test skipping failed videos with no retries left."""
        mock_settings.MAX_RETRIES = 3
        sample_video.status = VideoStatus.FAILED
        sample_video.retry_count = 3

        mock_manager.is_complete.side_effect = [False, True]
        mock_manager.get_current_video.return_value = sample_video
        mock_manager.get_progress.return_value = (0, 1)
        mock_manager.can_retry.return_value = False
        mock_manager.get_summary.return_value = {
            "total": 1,
            "completed": 0,
            "failed": 1,
            "pending": 0,
        }

        workflow._process_videos(mock_callbacks)

        mock_callbacks.on_video_skipped.assert_called_once()
        assert "no retries left" in mock_callbacks.on_video_skipped.call_args[0][1].lower()


class TestGetStateSummary:
    """Test get_state_summary method."""

    def test_get_state_summary_with_playlist(
        self, workflow, mock_manager, sample_playlist, sample_video
    ):
        """Test get_state_summary with active playlist."""
        mock_manager.state.current_playlist = sample_playlist
        mock_manager.get_current_video.return_value = sample_video
        mock_manager.get_progress.return_value = (1, 2)
        mock_manager.get_summary.return_value = {
            "total": 2,
            "completed": 1,
            "failed": 0,
            "pending": 1,
        }

        summary = workflow.get_state_summary()

        assert summary["playlist"]["title"] == "Test Playlist"
        assert summary["current_video"]["title"] == "Test Video"
        assert summary["progress"]["current"] == 1
        assert summary["progress"]["total"] == 2
        assert summary["summary"]["completed"] == 1

    def test_get_state_summary_no_playlist(self, workflow, mock_manager):
        """Test get_state_summary with no playlist."""
        mock_manager.state.current_playlist = None
        mock_manager.get_current_video.return_value = None
        mock_manager.get_progress.return_value = (0, 0)
        mock_manager.get_summary.return_value = {
            "total": 0,
            "completed": 0,
            "failed": 0,
            "pending": 0,
        }

        summary = workflow.get_state_summary()

        assert summary["playlist"] is None
        assert summary["current_video"] is None
        assert summary["progress"]["current"] == 0


class TestReset:
    """Test reset method."""

    def test_reset(self, workflow, mock_manager):
        """Test reset method."""
        workflow.reset()
        mock_manager.reset.assert_called_once()


class TestDownloadProgressCallback:
    """Test download progress callback integration."""

    @patch("app.workflow.settings")
    def test_download_progress_with_total_bytes(
        self,
        mock_settings,
        workflow,
        mock_downloader,
        mock_transcriber,
        mock_manager,
        mock_callbacks,
        sample_video,
        tmp_path,
    ):
        """Test download progress callback with total_bytes."""
        mock_settings.DELETE_AUDIO_AFTER_TRANSCRIPTION = False
        audio_path = tmp_path / "audio.m4a"
        audio_path.touch()

        # Capture the progress callback
        captured_callback = None

        def capture_callback(*args, **kwargs):
            nonlocal captured_callback
            captured_callback = kwargs.get("progress_callback")
            return audio_path

        mock_downloader.download_audio.side_effect = capture_callback
        mock_transcriber.transcribe.return_value = tmp_path / "transcript"

        workflow._process_single_video(sample_video, mock_callbacks)

        # Test the captured callback
        assert captured_callback is not None

        # Test with total_bytes
        captured_callback({
            "status": "downloading",
            "downloaded_bytes": 50,
            "total_bytes": 100,
        })
        mock_callbacks.on_download_progress.assert_called_with(50.0)

        # Test with finished
        captured_callback({"status": "finished"})
        mock_callbacks.on_download_progress.assert_called_with(100.0)


class TestTranscribeProgressCallback:
    """Test transcribe progress callback integration."""

    @patch("app.workflow.settings")
    def test_transcribe_progress_callback(
        self,
        mock_settings,
        workflow,
        mock_downloader,
        mock_transcriber,
        mock_manager,
        mock_callbacks,
        sample_video,
        tmp_path,
    ):
        """Test transcribe progress callback."""
        mock_settings.DELETE_AUDIO_AFTER_TRANSCRIPTION = False
        audio_path = tmp_path / "audio.m4a"
        audio_path.touch()
        mock_downloader.download_audio.return_value = audio_path

        # Capture the progress callback
        captured_callback = None

        def capture_callback(*args, **kwargs):
            nonlocal captured_callback
            captured_callback = kwargs.get("progress_callback")
            return tmp_path / "transcript"

        mock_transcriber.transcribe.side_effect = capture_callback

        workflow._process_single_video(sample_video, mock_callbacks)

        # Test the captured callback
        assert captured_callback is not None
        captured_callback(75.5)
        mock_callbacks.on_transcribe_progress.assert_called_with(75.5)
