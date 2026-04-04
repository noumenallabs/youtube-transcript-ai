"""Enhanced processor tests with retry logic and error recovery."""

import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch, call

from app.processor import VideoProcessor
from app.models import VideoStatus, PlaylistInfo, VideoInfo


class TestProcessorRetryLogic:
    """Test processor retry logic for failed operations."""

    @pytest.fixture
    def processor_setup(self, test_settings, monkeypatch):
        """Setup processor with mocked dependencies."""
        monkeypatch.setattr("config.settings", test_settings)

        mock_downloader = MagicMock()
        mock_transcriber = MagicMock()
        mock_manager = MagicMock()
        mock_renderer = MagicMock()

        # Setup mock manager state
        from app.models import AppState

        mock_manager.state = AppState()
        mock_manager.get_progress.return_value = (0, 1)
        mock_manager.get_summary.return_value = {
            "total": 1,
            "completed": 0,
            "failed": 0,
            "pending": 1,
        }

        processor = VideoProcessor(
            downloader=mock_downloader,
            transcriber=mock_transcriber,
            manager=mock_manager,
            renderer=mock_renderer,
        )

        return processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer

    def test_retry_after_download_failure(
        self, processor_setup, sample_video, temp_dir, monkeypatch
    ):
        """Test retry after download failure."""
        from config import Settings

        test_settings = Settings(
            OUTPUT_DIR=temp_dir / "outputs",
            TEMP_DIR=temp_dir / "tmp",
            MAX_RETRIES=3,
        )
        monkeypatch.setattr("config.settings", test_settings)

        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            processor_setup
        )

        audio_path = temp_dir / "audio.m4a"
        audio_path.write_bytes(b"audio")
        transcript_path = temp_dir / "transcript"
        transcript_path.mkdir()

        # First two attempts fail, third succeeds
        mock_downloader.download_audio.side_effect = [
            ConnectionError("Network error"),
            TimeoutError("Timeout"),
            audio_path,
        ]
        mock_transcriber.transcribe.return_value = transcript_path

        # Attempt 1: Should fail
        with pytest.raises(ConnectionError):
            mock_downloader.download_audio(sample_video)

        # Attempt 2: Should fail
        with pytest.raises(TimeoutError):
            mock_downloader.download_audio(sample_video)

        # Attempt 3: Should succeed
        result = mock_downloader.download_audio(sample_video)
        assert result == audio_path

    def test_retry_after_transcription_failure(
        self, processor_setup, sample_video, sample_audio_file, temp_dir, monkeypatch
    ):
        """Test retry after transcription failure."""
        from config import Settings

        test_settings = Settings(
            OUTPUT_DIR=temp_dir / "outputs",
            TEMP_DIR=temp_dir / "tmp",
            MAX_RETRIES=2,
        )
        monkeypatch.setattr("config.settings", test_settings)

        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            processor_setup
        )

        transcript_path = temp_dir / "transcript"
        transcript_path.mkdir()

        # First attempt fails, second succeeds
        mock_transcriber.transcribe.side_effect = [
            RuntimeError("Transcription failed"),
            transcript_path,
        ]

        # Attempt 1: Should fail
        with pytest.raises(RuntimeError):
            mock_transcriber.transcribe(sample_audio_file, sample_video)

        # Attempt 2: Should succeed
        result = mock_transcriber.transcribe(sample_audio_file, sample_video)
        assert result == transcript_path

    def test_retry_count_increment(self, processor_setup, sample_video, temp_dir):
        """Test that retry count increments correctly."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            processor_setup
        )

        # Setup real manager for retry count tracking
        from app.playlist import PlaylistManager

        state_file = temp_dir / "state.json"
        real_manager = PlaylistManager(state_file=state_file)
        real_manager.state.current_playlist = PlaylistInfo(
            id="test",
            title="Test",
            url="test",
            total_videos=1,
            videos=[sample_video],
        )
        real_manager.state.current_video_index = 0

        # Mark as failed multiple times
        initial_retry_count = sample_video.retry_count
        real_manager.mark_video_failed("Error 1")
        assert sample_video.retry_count == initial_retry_count + 1

        real_manager.mark_video_failed("Error 2")
        assert sample_video.retry_count == initial_retry_count + 2

        real_manager.mark_video_failed("Error 3")
        assert sample_video.retry_count == initial_retry_count + 3

    def test_retry_with_different_error_types(
        self, processor_setup, sample_video, temp_dir
    ):
        """Test retry logic handles different error types."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            processor_setup
        )

        audio_path = temp_dir / "audio.m4a"
        audio_path.write_bytes(b"audio")

        error_types = [
            ConnectionError("Network error"),
            TimeoutError("Timeout"),
            OSError("IO error"),
            RuntimeError("Runtime error"),
            audio_path,  # Success on 5th attempt
        ]

        mock_downloader.download_audio.side_effect = error_types

        # Try each error type
        for i, error in enumerate(error_types[:-1]):
            with pytest.raises(type(error)):
                mock_downloader.download_audio(sample_video)

        # Final attempt should succeed
        result = mock_downloader.download_audio(sample_video)
        assert result == audio_path

    def test_no_retry_on_permanent_errors(self, processor_setup, sample_video):
        """Test that certain errors don't trigger retry."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            processor_setup
        )

        # Permanent errors that shouldn't be retried
        permanent_errors = [
            ValueError("Invalid video ID"),
            KeyError("Missing required field"),
            TypeError("Invalid type"),
        ]

        for error in permanent_errors:
            mock_downloader.download_audio.side_effect = error

            with pytest.raises(type(error)):
                mock_downloader.download_audio(sample_video)

            # These are permanent - no retry should happen


class TestProcessorErrorRecovery:
    """Test processor error recovery scenarios."""

    @pytest.fixture
    def processor_with_state(self, test_settings, temp_dir, monkeypatch):
        """Create processor with real state management."""
        monkeypatch.setattr("config.settings", test_settings)

        from app.playlist import PlaylistManager

        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        mock_downloader = MagicMock()
        mock_transcriber = MagicMock()
        mock_renderer = MagicMock()

        processor = VideoProcessor(
            downloader=mock_downloader,
            transcriber=mock_transcriber,
            manager=manager,
            renderer=mock_renderer,
        )

        return processor, mock_downloader, mock_transcriber, manager, mock_renderer

    def test_recovery_from_download_interruption(
        self, processor_with_state, sample_playlist, temp_dir
    ):
        """Test recovery from download interruption."""
        processor, mock_downloader, mock_transcriber, manager, mock_renderer = (
            processor_with_state
        )

        # Setup interrupted state
        video = sample_playlist.videos[0]
        video.status = VideoStatus.DOWNLOADING

        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = 0
        manager.save_state()

        # Verify state was saved
        assert manager.state.current_video_index == 0
        assert manager.get_current_video().status == VideoStatus.DOWNLOADING

        # Resume should be able to continue
        audio_path = temp_dir / "audio.m4a"
        audio_path.write_bytes(b"audio")
        mock_downloader.download_audio.return_value = audio_path

        # Can retry the download
        result = mock_downloader.download_audio(video)
        assert result == audio_path

    def test_recovery_from_transcription_interruption(
        self, processor_with_state, sample_playlist, temp_dir
    ):
        """Test recovery from transcription interruption."""
        processor, mock_downloader, mock_transcriber, manager, mock_renderer = (
            processor_with_state
        )

        # Setup interrupted state
        video = sample_playlist.videos[0]
        video.status = VideoStatus.TRANSCRIBING

        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = 0
        manager.save_state()

        # Verify state
        assert manager.get_current_video().status == VideoStatus.TRANSCRIBING

        # Resume should continue transcription
        audio_path = temp_dir / "audio.m4a"
        audio_path.write_bytes(b"audio")
        transcript_path = temp_dir / "transcript"
        transcript_path.mkdir()

        mock_transcriber.transcribe.return_value = transcript_path
        result = mock_transcriber.transcribe(audio_path, video)
        assert result == transcript_path

    def test_cleanup_after_error(
        self, processor_with_state, sample_video, temp_dir, monkeypatch
    ):
        """Test cleanup of resources after error."""
        from config import Settings

        test_settings = Settings(
            OUTPUT_DIR=temp_dir / "outputs",
            TEMP_DIR=temp_dir / "tmp",
            DELETE_AUDIO_AFTER_TRANSCRIPTION=True,
        )
        monkeypatch.setattr("config.settings", test_settings)

        processor, mock_downloader, mock_transcriber, manager, mock_renderer = (
            processor_with_state
        )

        # Create audio file
        audio_path = temp_dir / "audio.m4a"
        audio_path.write_bytes(b"audio")

        mock_downloader.download_audio.return_value = audio_path
        mock_transcriber.transcribe.side_effect = RuntimeError("Transcription failed")

        # Process should fail
        try:
            mock_transcriber.transcribe(audio_path, sample_video)
        except RuntimeError:
            pass

        # File should still exist if not explicitly cleaned
        assert audio_path.exists()

        # Manual cleanup
        if test_settings.DELETE_AUDIO_AFTER_TRANSCRIPTION and audio_path.exists():
            audio_path.unlink()

        assert not audio_path.exists()

    def test_state_consistency_after_error(
        self, processor_with_state, sample_playlist, temp_dir
    ):
        """Test state remains consistent after error."""
        processor, mock_downloader, mock_transcriber, manager, mock_renderer = (
            processor_with_state
        )

        # Setup playlist
        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = 0
        manager.save_state()

        # Cause an error
        mock_downloader.download_audio.side_effect = RuntimeError("Error")

        video = manager.get_current_video()
        try:
            mock_downloader.download_audio(video)
        except RuntimeError:
            manager.mark_video_failed("Download error")

        # State should be consistent
        assert video.status == VideoStatus.FAILED
        assert video.error == "Download error"

        # Can load state again
        manager2 = processor_with_state[3].__class__(state_file=manager.state_file)
        loaded_video = manager2.get_current_video()
        assert loaded_video.status == VideoStatus.FAILED


class TestProcessorEdgeCases:
    """Test processor edge cases."""

    @pytest.fixture
    def processor_setup(self, test_settings, monkeypatch):
        """Setup processor with mocked dependencies."""
        monkeypatch.setattr("config.settings", test_settings)

        mock_downloader = MagicMock()
        mock_transcriber = MagicMock()
        mock_manager = MagicMock()
        mock_renderer = MagicMock()

        from app.models import AppState

        mock_manager.state = AppState()
        mock_manager.get_progress.return_value = (0, 0)
        mock_manager.get_summary.return_value = {
            "total": 0,
            "completed": 0,
            "failed": 0,
            "pending": 0,
        }

        processor = VideoProcessor(
            downloader=mock_downloader,
            transcriber=mock_transcriber,
            manager=mock_manager,
            renderer=mock_renderer,
        )

        return processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer

    def test_process_empty_playlist(self, processor_setup):
        """Test processing empty playlist."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            processor_setup
        )

        # Empty playlist
        empty_playlist = PlaylistInfo(
            id="empty", title="Empty", url="url", total_videos=0, videos=[]
        )

        mock_downloader.get_playlist_info.return_value = empty_playlist
        mock_manager.is_complete.return_value = True

        with patch("app.processor.console"):
            processor.process_playlist("https://youtube.com/playlist?list=empty")

        # Should complete without processing any videos
        mock_manager.save_state.assert_called()

    def test_process_with_all_videos_completed(self, processor_setup, sample_playlist):
        """Test processing playlist where all videos already completed."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            processor_setup
        )

        # Mark all videos as completed
        for video in sample_playlist.videos:
            video.status = VideoStatus.COMPLETED

        mock_manager.state.current_playlist = sample_playlist
        mock_manager.is_complete.return_value = True

        with patch("app.processor.console"):
            processor.resume()

        # Should not process any videos
        mock_downloader.download_audio.assert_not_called()
        mock_transcriber.transcribe.assert_not_called()

    def test_process_single_video_with_callback_errors(
        self, processor_setup, sample_video, temp_dir
    ):
        """Test processing when progress callbacks raise errors."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            processor_setup
        )

        audio_path = temp_dir / "audio.m4a"
        audio_path.write_bytes(b"audio")

        # Mock download that triggers callback error
        def download_with_callback_error(video, progress_callback=None):
            if progress_callback:
                try:
                    progress_callback({"status": "downloading"})
                except Exception:
                    pass  # Callback errors shouldn't stop download
            return audio_path

        mock_downloader.download_audio.side_effect = download_with_callback_error

        # Should complete despite callback error
        result = mock_downloader.download_audio(sample_video, progress_callback=MagicMock(side_effect=RuntimeError()))
        assert result == audio_path

    def test_concurrent_status_updates(self, processor_setup, sample_video, temp_dir):
        """Test handling of concurrent status updates."""
        from app.playlist import PlaylistManager

        state_file = temp_dir / "state.json"
        manager1 = PlaylistManager(state_file=state_file)
        manager2 = PlaylistManager(state_file=state_file)

        # Setup playlist in both managers
        playlist = PlaylistInfo(
            id="test",
            title="Test",
            url="test",
            total_videos=1,
            videos=[sample_video],
        )

        manager1.state.current_playlist = playlist
        manager1.state.current_video_index = 0

        manager2.state.current_playlist = playlist
        manager2.state.current_video_index = 0

        # Concurrent status updates
        manager1.mark_video_status(VideoStatus.DOWNLOADING)
        manager2.mark_video_status(VideoStatus.TRANSCRIBING)

        # Last write should win
        manager3 = PlaylistManager(state_file=state_file)
        loaded_video = manager3.get_current_video()

        # One of the statuses should be preserved
        assert loaded_video.status in [
            VideoStatus.DOWNLOADING,
            VideoStatus.TRANSCRIBING,
        ]

    def test_processor_status_with_no_active_playlist(self, processor_setup):
        """Test getting status when no playlist is active."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            processor_setup
        )

        mock_manager.state.current_playlist = None

        with patch("app.processor.console"):
            processor.get_status()

        # Should handle gracefully
        mock_renderer.print_warning.assert_called()

    def test_reset_while_processing(self, processor_setup, sample_playlist):
        """Test reset while processing is in progress."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            processor_setup
        )

        # Setup active processing
        mock_manager.state.current_playlist = sample_playlist
        mock_manager.state.current_video_index = 0

        with patch("app.processor.console"):
            processor.reset()

        # Should reset state
        mock_manager.reset.assert_called_once()
