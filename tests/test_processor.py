"""Unit tests for video processor."""

import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch, call

from app.processor import VideoProcessor
from app.models import VideoStatus


class TestVideoProcessor:
    """Tests for VideoProcessor class."""

    @pytest.fixture
    def mock_downloader(self):
        """Create a mock VideoDownloader."""
        return MagicMock()

    @pytest.fixture
    def mock_transcriber(self):
        """Create a mock Transcriber."""
        return MagicMock()

    @pytest.fixture
    def mock_manager(self):
        """Create a mock PlaylistManager."""
        return MagicMock()

    @pytest.fixture
    def mock_renderer(self):
        """Create a mock ProgressRenderer."""
        return MagicMock()

    @pytest.fixture
    def processor(self, test_settings, monkeypatch, mock_downloader, mock_transcriber, mock_manager, mock_renderer):
        """Create a VideoProcessor instance with mocked dependencies."""
        monkeypatch.setattr("config.settings", test_settings)

        # Use dependency injection instead of patching
        processor = VideoProcessor(
            downloader=mock_downloader,
            transcriber=mock_transcriber,
            manager=mock_manager,
            renderer=mock_renderer,
        )
        return processor

    def test_init_with_defaults(self):
        """Test processor initialization with default dependencies."""
        with patch("app.processor.VideoDownloader") as mock_downloader, \
             patch("app.processor.Transcriber") as mock_transcriber, \
             patch("app.processor.PlaylistManager") as mock_manager, \
             patch("app.processor.ProgressRenderer") as mock_renderer:

            processor = VideoProcessor()

            # Should create default dependencies when none provided
            mock_downloader.assert_called_once()
            mock_transcriber.assert_called_once()
            mock_manager.assert_called_once()
            mock_renderer.assert_called_once()

    def test_init_with_injected_dependencies(self, mock_downloader, mock_transcriber, mock_manager, mock_renderer):
        """Test processor initialization with injected dependencies."""
        processor = VideoProcessor(
            downloader=mock_downloader,
            transcriber=mock_transcriber,
            manager=mock_manager,
            renderer=mock_renderer,
        )

        # Should use injected dependencies
        assert processor.downloader is mock_downloader
        assert processor.transcriber is mock_transcriber
        assert processor.manager is mock_manager
        assert processor.renderer is mock_renderer

    def test_process_playlist_fetches_info(self, processor, sample_playlist):
        """Test that process_playlist fetches playlist info."""
        processor.downloader.get_playlist_info.return_value = sample_playlist
        processor.manager.is_complete.return_value = True

        with patch("app.processor.console"):
            processor.process_playlist("https://youtube.com/playlist?list=test")

        processor.downloader.get_playlist_info.assert_called_once()

    def test_process_playlist_saves_state(self, processor, sample_playlist):
        """Test that playlist info is saved to state."""
        processor.downloader.get_playlist_info.return_value = sample_playlist
        processor.manager.is_complete.return_value = True

        with patch("app.processor.console"):
            processor.process_playlist("https://youtube.com/playlist?list=test")

        assert processor.manager.state.current_playlist == sample_playlist
        assert processor.manager.state.current_video_index == 0
        processor.manager.save_state.assert_called()

    def test_process_playlist_handles_error(self, processor):
        """Test error handling in process_playlist."""
        processor.downloader.get_playlist_info.side_effect = Exception("Network error")

        with patch("app.processor.console"), pytest.raises(Exception, match="Network error"):
            processor.process_playlist("https://youtube.com/playlist?list=test")

    def test_resume_with_no_playlist(self, processor):
        """Test resume with no active playlist."""
        processor.manager.state.current_playlist = None

        with patch("app.processor.console") as mock_console:
            processor.resume()

        # Should print message and return early
        mock_console.print.assert_called()

    def test_resume_with_active_playlist(self, processor, sample_playlist):
        """Test resume with active playlist."""
        processor.manager.state.current_playlist = sample_playlist
        processor.manager.is_complete.return_value = True

        with patch("app.processor.console"):
            processor.resume()

        processor.manager.is_complete.assert_called()

    def test_get_status_no_playlist(self, processor):
        """Test get_status with no playlist."""
        processor.manager.state.current_playlist = None

        with patch("app.processor.console") as mock_console:
            processor.get_status()

        mock_console.print.assert_called()

    def test_get_status_with_playlist(self, processor, sample_app_state):
        """Test get_status with active playlist."""
        processor.manager.state = sample_app_state
        processor.manager.get_current_video.return_value = sample_app_state.get_current_video()
        processor.manager.get_progress.return_value = (0, 2)
        processor.manager.get_summary.return_value = {
            "total": 2,
            "completed": 0,
            "failed": 0,
            "pending": 2,
        }

        with patch("app.processor.console"):
            processor.get_status()

        processor.manager.get_progress.assert_called_once()
        processor.manager.get_summary.assert_called_once()

    def test_reset(self, processor):
        """Test reset functionality."""
        with patch("app.processor.console"):
            processor.reset()

        processor.manager.reset.assert_called_once()

    def test_retry_failed_no_playlist(self, processor):
        """Test retry_failed with no playlist."""
        processor.manager.state.current_playlist = None

        with patch("app.processor.console"):
            processor.retry_failed()

        # Should return early without processing
        processor.manager.save_state.assert_not_called()

    def test_retry_failed_no_failed_videos(self, processor, sample_playlist):
        """Test retry_failed with no failed videos."""
        processor.manager.state.current_playlist = sample_playlist
        # All videos are pending (default status)

        with patch("app.processor.console"):
            processor.retry_failed()

        # Should not process videos
        processor.manager.is_complete.assert_not_called()

    def test_retry_failed_with_failed_videos(self, processor, sample_playlist):
        """Test retry_failed with failed videos."""
        processor.manager.state.current_playlist = sample_playlist
        sample_playlist.videos[0].status = VideoStatus.FAILED
        sample_playlist.videos[0].error = "Test error"
        sample_playlist.videos[0].retry_count = 1
        processor.manager.is_complete.return_value = True

        with patch("app.processor.console"):
            processor.retry_failed()

        # Should reset failed video to pending
        assert sample_playlist.videos[0].status == VideoStatus.PENDING
        assert sample_playlist.videos[0].error is None
        assert sample_playlist.videos[0].retry_count == 0
        processor.manager.save_state.assert_called()

    def test_format_status(self, processor):
        """Test status formatting."""
        result = processor._format_status(VideoStatus.PENDING)
        assert "Pending" in result

        result = processor._format_status(VideoStatus.DOWNLOADING)
        assert "Downloading" in result

        result = processor._format_status(VideoStatus.TRANSCRIBING)
        assert "Transcribing" in result

        result = processor._format_status(VideoStatus.COMPLETED)
        assert "Completed" in result

        result = processor._format_status(VideoStatus.FAILED)
        assert "Failed" in result

        result = processor._format_status(None)
        assert "Idle" in result

    def test_print_summary(self, processor):
        """Test printing summary."""
        processor.manager.get_summary.return_value = {
            "total": 10,
            "completed": 7,
            "failed": 2,
            "pending": 1,
        }

        with patch("app.processor.console") as mock_console:
            processor._print_summary()

        processor.manager.get_summary.assert_called_once()
        mock_console.print.assert_called()

    def test_create_header_no_playlist(self, processor):
        """Test header creation with no playlist."""
        processor.manager.state.current_playlist = None

        panel = processor._create_header()
        assert panel is not None

    def test_create_header_with_playlist(self, processor, sample_playlist):
        """Test header creation with playlist."""
        processor.manager.state.current_playlist = sample_playlist
        processor.start_time = 1000.0

        with patch("time.time", return_value=1100.0):
            panel = processor._create_header()

        assert panel is not None

    def test_create_status_panel(self, processor, sample_video):
        """Test status panel creation."""
        processor.manager.get_summary.return_value = {
            "total": 2,
            "completed": 1,
            "failed": 0,
            "pending": 1,
        }
        processor.manager.get_progress.return_value = (1, 2)

        panel = processor._create_status_panel(sample_video)
        assert panel is not None

    @patch("app.processor.Live")
    @patch("app.processor.Progress")
    def test_process_videos_skips_completed(
        self, mock_progress_class, mock_live, processor, sample_playlist
    ):
        """Test that completed videos are skipped."""
        sample_playlist.videos[0].status = VideoStatus.COMPLETED
        sample_playlist.videos[1].status = VideoStatus.PENDING

        processor.manager.state.current_playlist = sample_playlist
        processor.manager.state.current_video_index = 0
        processor.manager.get_current_video.side_effect = [
            sample_playlist.videos[0],
            sample_playlist.videos[1],
            None,
        ]
        processor.manager.is_complete.side_effect = [False, False, True]
        processor.manager.get_progress.return_value = (0, 2)

        processor._process_videos()

        # Should move to next without processing first video
        assert processor.manager.move_to_next_video.call_count >= 1

    @patch("app.processor.Live")
    @patch("app.processor.Progress")
    def test_process_videos_skips_failed_no_retries(
        self, mock_progress_class, mock_live, processor, sample_playlist
    ):
        """Test that failed videos with no retries are skipped."""
        sample_playlist.videos[0].status = VideoStatus.FAILED
        sample_playlist.videos[0].retry_count = 5

        processor.manager.state.current_playlist = sample_playlist
        processor.manager.get_current_video.side_effect = [
            sample_playlist.videos[0],
            None,
        ]
        processor.manager.is_complete.side_effect = [False, True]
        processor.manager.get_progress.return_value = (0, 1)
        processor.manager.can_retry.return_value = False

        processor._process_videos()

        # Should skip video
        processor.manager.move_to_next_video.assert_called()

    def test_process_single_video_live_success(
        self, processor, sample_video, sample_audio_file, temp_dir, test_settings
    ):
        """Test successful single video processing."""
        transcript_path = temp_dir / "transcript"
        transcript_path.mkdir()

        processor.downloader.download_audio.return_value = sample_audio_file
        processor.transcriber.transcribe.return_value = transcript_path

        mock_progress = MagicMock()
        mock_download_task = 1
        mock_transcribe_task = 2
        mock_layout = MagicMock()

        processor._process_single_video_live(
            sample_video, mock_progress, mock_download_task, mock_transcribe_task, mock_layout
        )

        processor.downloader.download_audio.assert_called_once()
        processor.transcriber.transcribe.assert_called_once()
        processor.manager.mark_video_completed.assert_called_once_with(transcript_path)

    def test_process_single_video_live_cleans_up_audio(
        self, processor, sample_video, sample_audio_file, temp_dir, test_settings, monkeypatch
    ):
        """Test that audio file is cleaned up after transcription."""
        monkeypatch.setattr("config.settings", test_settings)
        test_settings.DELETE_AUDIO_AFTER_TRANSCRIPTION = True

        transcript_path = temp_dir / "transcript"
        transcript_path.mkdir()

        processor.downloader.download_audio.return_value = sample_audio_file
        processor.transcriber.transcribe.return_value = transcript_path

        mock_progress = MagicMock()
        mock_layout = MagicMock()

        # File should exist before
        assert sample_audio_file.exists()

        processor._process_single_video_live(
            sample_video, mock_progress, 1, 2, mock_layout
        )

        # File should be deleted after
        assert not sample_audio_file.exists()

    def test_process_single_video_live_keeps_audio_if_configured(
        self, processor, sample_video, sample_audio_file, temp_dir, test_settings, monkeypatch
    ):
        """Test that audio file is kept if configured."""
        monkeypatch.setattr("config.settings", test_settings)
        test_settings.DELETE_AUDIO_AFTER_TRANSCRIPTION = False

        transcript_path = temp_dir / "transcript"
        transcript_path.mkdir()

        processor.downloader.download_audio.return_value = sample_audio_file
        processor.transcriber.transcribe.return_value = transcript_path

        mock_progress = MagicMock()
        mock_layout = MagicMock()

        processor._process_single_video_live(
            sample_video, mock_progress, 1, 2, mock_layout
        )

        # File should still exist
        assert sample_audio_file.exists()

    def test_process_single_video_live_updates_status(
        self, processor, sample_video, sample_audio_file, temp_dir
    ):
        """Test that video status is updated during processing."""
        transcript_path = temp_dir / "transcript"
        transcript_path.mkdir()

        processor.downloader.download_audio.return_value = sample_audio_file
        processor.transcriber.transcribe.return_value = transcript_path

        mock_progress = MagicMock()
        mock_layout = MagicMock()

        processor._process_single_video_live(
            sample_video, mock_progress, 1, 2, mock_layout
        )

        # Should mark as downloading and transcribing
        calls = processor.manager.mark_video_status.call_args_list
        statuses = [call[0][0] for call in calls]
        assert VideoStatus.DOWNLOADING in statuses
        assert VideoStatus.TRANSCRIBING in statuses
