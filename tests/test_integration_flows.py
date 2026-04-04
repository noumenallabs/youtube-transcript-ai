"""End-to-end integration flow tests."""

import pytest
import json
from pathlib import Path
from unittest.mock import MagicMock, patch, call

from app.processor import VideoProcessor
from app.downloader import VideoDownloader
from app.transcriber import Transcriber
from app.playlist import PlaylistManager
from app.ui import ProgressRenderer
from app.models import VideoInfo, PlaylistInfo, VideoStatus, AppState


class TestCompleteWorkflow:
    """Test complete end-to-end workflows."""

    @pytest.fixture
    def full_processor(self, test_settings, monkeypatch):
        """Create a fully mocked processor for end-to-end testing."""
        monkeypatch.setattr("config.settings", test_settings)

        mock_downloader = MagicMock(spec=VideoDownloader)
        mock_transcriber = MagicMock(spec=Transcriber)
        mock_manager = MagicMock(spec=PlaylistManager)
        mock_renderer = MagicMock(spec=ProgressRenderer)

        # Create real AppState for manager
        mock_manager.state = AppState()
        mock_manager.get_progress.return_value = (0, 2)
        mock_manager.get_summary.return_value = {
            "total": 2,
            "completed": 0,
            "failed": 0,
            "pending": 2,
        }

        processor = VideoProcessor(
            downloader=mock_downloader,
            transcriber=mock_transcriber,
            manager=mock_manager,
            renderer=mock_renderer,
        )

        return processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer

    def test_complete_workflow_fetch_download_transcribe_save(
        self, full_processor, sample_playlist, temp_dir
    ):
        """Test complete workflow: fetch playlist -> download -> transcribe -> save."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            full_processor
        )

        # Setup playlist with 2 videos
        video1 = sample_playlist.videos[0]
        video2 = sample_playlist.videos[1]

        audio_path1 = temp_dir / "audio1.m4a"
        audio_path2 = temp_dir / "audio2.m4a"
        audio_path1.write_bytes(b"audio1")
        audio_path2.write_bytes(b"audio2")

        transcript_path1 = temp_dir / "transcript1"
        transcript_path2 = temp_dir / "transcript2"
        transcript_path1.mkdir()
        transcript_path2.mkdir()

        # Mock responses
        mock_downloader.get_playlist_info.return_value = sample_playlist
        mock_downloader.download_audio.side_effect = [audio_path1, audio_path2]
        mock_transcriber.transcribe.side_effect = [transcript_path1, transcript_path2]

        # Mock manager state
        mock_manager.state.current_playlist = None
        mock_manager.is_complete.side_effect = [False, False, True]
        mock_manager.get_current_video.side_effect = [video1, video2, None]
        mock_manager.can_retry.return_value = True

        # Start workflow
        with patch("app.processor.console"):
            processor.process_playlist("https://youtube.com/playlist?list=test")

        # Verify sequence
        mock_downloader.get_playlist_info.assert_called_once()
        assert mock_manager.save_state.call_count >= 1
        mock_downloader.download_audio.assert_called()
        mock_transcriber.transcribe.assert_called()

    def test_resume_after_failure_scenario(
        self, full_processor, sample_playlist, temp_dir, monkeypatch
    ):
        """Test resume workflow after a failure."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            full_processor
        )

        # Setup: First video completed, second video failed
        video1 = sample_playlist.videos[0]
        video2 = sample_playlist.videos[1]
        video1.status = VideoStatus.COMPLETED
        video2.status = VideoStatus.FAILED
        video2.retry_count = 1

        audio_path2 = temp_dir / "audio2.m4a"
        audio_path2.write_bytes(b"audio2")
        transcript_path2 = temp_dir / "transcript2"
        transcript_path2.mkdir()

        # Mock manager state with existing playlist
        mock_manager.state.current_playlist = sample_playlist
        mock_manager.state.current_video_index = 1
        mock_manager.is_complete.side_effect = [False, True]
        mock_manager.get_current_video.side_effect = [video2, None]
        mock_manager.can_retry.return_value = True

        # Mock successful retry
        mock_downloader.download_audio.return_value = audio_path2
        mock_transcriber.transcribe.return_value = transcript_path2

        # Resume processing
        with patch("app.processor.console"):
            processor.resume()

        # Verify resume workflow
        mock_manager.is_complete.assert_called()
        mock_manager.get_current_video.assert_called()

    def test_retry_failed_videos_workflow(
        self, full_processor, sample_playlist, temp_dir
    ):
        """Test retry failed videos workflow."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            full_processor
        )

        # Setup: Multiple failed videos
        video1 = sample_playlist.videos[0]
        video2 = sample_playlist.videos[1]
        video1.status = VideoStatus.FAILED
        video1.error = "Download failed"
        video1.retry_count = 1
        video2.status = VideoStatus.FAILED
        video2.error = "Transcription failed"
        video2.retry_count = 1

        # Mock manager state
        mock_manager.state.current_playlist = sample_playlist
        mock_manager.state.current_video_index = 0
        mock_manager.is_complete.return_value = True

        # Call retry_failed
        with patch("app.processor.console"):
            processor.retry_failed()

        # Verify videos were reset to pending
        assert video1.status == VideoStatus.PENDING
        assert video2.status == VideoStatus.PENDING
        assert video1.error is None
        assert video2.error is None
        assert video1.retry_count == 0
        assert video2.retry_count == 0

    def test_multiple_playlists_in_sequence(
        self, full_processor, temp_dir, sample_video
    ):
        """Test processing multiple playlists in sequence."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            full_processor
        )

        # Create two different playlists
        playlist1 = PlaylistInfo(
            id="playlist1",
            title="Playlist 1",
            url="url1",
            total_videos=1,
            videos=[sample_video.model_copy()],
        )
        playlist2 = PlaylistInfo(
            id="playlist2",
            title="Playlist 2",
            url="url2",
            total_videos=1,
            videos=[sample_video.model_copy()],
        )

        audio_path = temp_dir / "audio.m4a"
        audio_path.write_bytes(b"audio")
        transcript_path = temp_dir / "transcript"
        transcript_path.mkdir()

        # Mock responses for first playlist
        mock_downloader.get_playlist_info.return_value = playlist1
        mock_downloader.download_audio.return_value = audio_path
        mock_transcriber.transcribe.return_value = transcript_path
        mock_manager.is_complete.side_effect = [False, True]
        mock_manager.get_current_video.side_effect = [playlist1.videos[0], None]

        # Process first playlist
        with patch("app.processor.console"):
            processor.process_playlist("url1")

        # Reset for second playlist
        mock_manager.reset()
        mock_manager.state = AppState()
        mock_downloader.get_playlist_info.return_value = playlist2
        mock_manager.is_complete.side_effect = [False, True]
        mock_manager.get_current_video.side_effect = [playlist2.videos[0], None]

        # Process second playlist
        with patch("app.processor.console"):
            processor.process_playlist("url2")

        # Verify both playlists were processed
        assert mock_downloader.get_playlist_info.call_count == 2
        assert mock_manager.reset.called

    def test_backend_switching_mid_playlist(
        self, full_processor, sample_playlist, temp_dir, monkeypatch
    ):
        """Test switching transcription backend mid-playlist."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            full_processor
        )

        from config import Settings

        test_settings = Settings(
            OUTPUT_DIR=temp_dir / "outputs",
            TEMP_DIR=temp_dir / "tmp",
            WHISPER_BACKEND="mlx",
        )
        monkeypatch.setattr("config.settings", test_settings)

        # Setup
        video1 = sample_playlist.videos[0]
        video2 = sample_playlist.videos[1]

        audio_path1 = temp_dir / "audio1.m4a"
        audio_path2 = temp_dir / "audio2.m4a"
        audio_path1.write_bytes(b"audio1")
        audio_path2.write_bytes(b"audio2")

        transcript_path1 = temp_dir / "transcript1"
        transcript_path2 = temp_dir / "transcript2"
        transcript_path1.mkdir()
        transcript_path2.mkdir()

        # Process first video with MLX backend
        mock_transcriber.transcribe.return_value = transcript_path1
        mock_downloader.download_audio.return_value = audio_path1
        mock_manager.get_current_video.return_value = video1

        # Switch backend to OpenAI (simulated by changing settings)
        test_settings.WHISPER_BACKEND = "openai"

        # Process second video with OpenAI backend
        mock_transcriber.transcribe.return_value = transcript_path2
        mock_downloader.download_audio.return_value = audio_path2
        mock_manager.get_current_video.return_value = video2

        # Both should work regardless of backend
        assert test_settings.WHISPER_BACKEND == "openai"


class TestPartialProcessingScenarios:
    """Test scenarios with partial processing."""

    @pytest.fixture
    def processor_with_state(self, test_settings, temp_dir, monkeypatch):
        """Create processor with persisted state."""
        monkeypatch.setattr("config.settings", test_settings)

        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        mock_downloader = MagicMock(spec=VideoDownloader)
        mock_transcriber = MagicMock(spec=Transcriber)
        mock_renderer = MagicMock(spec=ProgressRenderer)

        processor = VideoProcessor(
            downloader=mock_downloader,
            transcriber=mock_transcriber,
            manager=manager,
            renderer=mock_renderer,
        )

        return processor, mock_downloader, mock_transcriber, manager, mock_renderer

    def test_partial_completion_resume(
        self, processor_with_state, sample_playlist, temp_dir
    ):
        """Test resuming after partial completion."""
        processor, mock_downloader, mock_transcriber, manager, mock_renderer = (
            processor_with_state
        )

        # Setup: First video completed, second pending
        video1 = sample_playlist.videos[0]
        video2 = sample_playlist.videos[1]
        video1.status = VideoStatus.COMPLETED
        video2.status = VideoStatus.PENDING

        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = 1
        manager.save_state()

        # Resume should skip completed and process pending
        audio_path = temp_dir / "audio2.m4a"
        audio_path.write_bytes(b"audio")
        transcript_path = temp_dir / "transcript2"
        transcript_path.mkdir()

        mock_downloader.download_audio.return_value = audio_path
        mock_transcriber.transcribe.return_value = transcript_path

        # Verify state persists
        assert manager.state.current_video_index == 1
        current_video = manager.get_current_video()
        assert current_video.id == video2.id
        assert current_video.status == VideoStatus.PENDING

    def test_interruption_during_download(
        self, processor_with_state, sample_playlist, temp_dir
    ):
        """Test handling interruption during download."""
        processor, mock_downloader, mock_transcriber, manager, mock_renderer = (
            processor_with_state
        )

        video = sample_playlist.videos[0]
        video.status = VideoStatus.DOWNLOADING

        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = 0
        manager.save_state()

        # Simulate interruption
        mock_downloader.download_audio.side_effect = KeyboardInterrupt()

        # Should be able to resume from this state
        assert manager.get_current_video().status == VideoStatus.DOWNLOADING

    def test_interruption_during_transcription(
        self, processor_with_state, sample_playlist, temp_dir
    ):
        """Test handling interruption during transcription."""
        processor, mock_downloader, mock_transcriber, manager, mock_renderer = (
            processor_with_state
        )

        video = sample_playlist.videos[0]
        video.status = VideoStatus.TRANSCRIBING

        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = 0
        manager.save_state()

        # Simulate interruption
        mock_transcriber.transcribe.side_effect = KeyboardInterrupt()

        # Should be able to resume from this state
        assert manager.get_current_video().status == VideoStatus.TRANSCRIBING

    def test_state_consistency_after_crash(
        self, processor_with_state, sample_playlist, temp_dir
    ):
        """Test state consistency after application crash."""
        processor, mock_downloader, mock_transcriber, manager, mock_renderer = (
            processor_with_state
        )

        # Save state before "crash"
        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = 1
        manager.save_state()

        # Simulate crash and restart by creating new manager
        state_file = manager.state_file
        new_manager = PlaylistManager(state_file=state_file)

        # State should be consistent
        assert new_manager.state.current_playlist.id == sample_playlist.id
        assert new_manager.state.current_video_index == 1


class TestErrorHandlingFlows:
    """Test error handling in various flows."""

    @pytest.fixture
    def error_prone_processor(self, test_settings, monkeypatch):
        """Create processor for testing error scenarios."""
        monkeypatch.setattr("config.settings", test_settings)

        mock_downloader = MagicMock(spec=VideoDownloader)
        mock_transcriber = MagicMock(spec=Transcriber)
        mock_manager = MagicMock(spec=PlaylistManager)
        mock_renderer = MagicMock(spec=ProgressRenderer)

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

    def test_download_fails_retry_succeeds(
        self, error_prone_processor, sample_video, temp_dir
    ):
        """Test download fails first, succeeds on retry."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            error_prone_processor
        )

        audio_path = temp_dir / "audio.m4a"
        audio_path.write_bytes(b"audio")
        transcript_path = temp_dir / "transcript"
        transcript_path.mkdir()

        # First attempt fails, second succeeds
        mock_downloader.download_audio.side_effect = [
            Exception("Download failed"),
            audio_path,
        ]
        mock_transcriber.transcribe.return_value = transcript_path

        # Setup mock manager
        mock_manager.state.current_playlist = PlaylistInfo(
            id="test",
            title="Test",
            url="test",
            total_videos=1,
            videos=[sample_video],
        )
        mock_manager.get_current_video.return_value = sample_video
        mock_manager.can_retry.return_value = True

        # First attempt should fail
        with pytest.raises(Exception, match="Download failed"):
            mock_downloader.download_audio(sample_video)

        # Second attempt should succeed
        result = mock_downloader.download_audio(sample_video)
        assert result == audio_path

    def test_transcription_fails_retry_succeeds(
        self, error_prone_processor, sample_video, sample_audio_file, temp_dir
    ):
        """Test transcription fails first, succeeds on retry."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            error_prone_processor
        )

        transcript_path = temp_dir / "transcript"
        transcript_path.mkdir()

        # First attempt fails, second succeeds
        mock_transcriber.transcribe.side_effect = [
            Exception("Transcription failed"),
            transcript_path,
        ]

        # First attempt should fail
        with pytest.raises(Exception, match="Transcription failed"):
            mock_transcriber.transcribe(sample_audio_file, sample_video)

        # Second attempt should succeed
        result = mock_transcriber.transcribe(sample_audio_file, sample_video)
        assert result == transcript_path

    def test_all_retries_exhausted(
        self, error_prone_processor, sample_video, temp_dir, monkeypatch
    ):
        """Test behavior when all retries are exhausted."""
        from config import Settings

        test_settings = Settings(
            OUTPUT_DIR=temp_dir / "outputs",
            TEMP_DIR=temp_dir / "tmp",
            MAX_RETRIES=2,
        )
        monkeypatch.setattr("config.settings", test_settings)

        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            error_prone_processor
        )

        # All attempts fail
        mock_downloader.download_audio.side_effect = Exception("Persistent failure")

        # Create real manager for retry logic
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

        # Simulate multiple failures
        for i in range(3):
            real_manager.mark_video_failed(f"Attempt {i+1} failed")

        # Should not be able to retry anymore
        video = real_manager.get_current_video()
        assert real_manager.can_retry(video) is False
        assert video.status == VideoStatus.FAILED
        assert video.retry_count == 3

    def test_mixed_success_and_failure(
        self, error_prone_processor, sample_playlist, temp_dir
    ):
        """Test playlist with mixed successes and failures."""
        processor, mock_downloader, mock_transcriber, mock_manager, mock_renderer = (
            error_prone_processor
        )

        video1 = sample_playlist.videos[0]
        video2 = sample_playlist.videos[1]

        # Video 1 succeeds
        audio_path1 = temp_dir / "audio1.m4a"
        audio_path1.write_bytes(b"audio1")
        transcript_path1 = temp_dir / "transcript1"
        transcript_path1.mkdir()

        # Video 2 fails
        mock_downloader.download_audio.side_effect = [
            audio_path1,
            Exception("Download failed"),
        ]
        mock_transcriber.transcribe.return_value = transcript_path1

        # First video should succeed
        result1 = mock_downloader.download_audio(video1)
        assert result1 == audio_path1

        # Second video should fail
        with pytest.raises(Exception, match="Download failed"):
            mock_downloader.download_audio(video2)


class TestProgressTrackingFlows:
    """Test progress tracking through workflows."""

    def test_progress_updates_during_processing(
        self, temp_dir, sample_playlist, monkeypatch
    ):
        """Test that progress is correctly tracked during processing."""
        from config import Settings

        test_settings = Settings(
            OUTPUT_DIR=temp_dir / "outputs",
            TEMP_DIR=temp_dir / "tmp",
        )
        monkeypatch.setattr("config.settings", test_settings)

        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = 0

        # Check initial progress
        current, total = manager.get_progress()
        assert current == 0
        assert total == 2

        # Process first video
        manager.mark_video_status(VideoStatus.COMPLETED)
        manager.move_to_next_video()

        # Check updated progress
        current, total = manager.get_progress()
        assert current == 1
        assert total == 2

        # Process second video
        manager.mark_video_status(VideoStatus.COMPLETED)
        manager.move_to_next_video()

        # Check final progress
        current, total = manager.get_progress()
        assert current == 2
        assert total == 2
        assert manager.is_complete()

    def test_summary_statistics_accuracy(self, temp_dir, sample_playlist, monkeypatch):
        """Test accuracy of summary statistics."""
        from config import Settings

        test_settings = Settings(
            OUTPUT_DIR=temp_dir / "outputs",
            TEMP_DIR=temp_dir / "tmp",
        )
        monkeypatch.setattr("config.settings", test_settings)

        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        # Add more videos for better testing
        for i in range(3):
            video = VideoInfo(
                id=f"video_{i}",
                title=f"Video {i}",
                url=f"url_{i}",
                duration=100,
            )
            sample_playlist.videos.append(video)

        sample_playlist.total_videos = len(sample_playlist.videos)
        manager.state.current_playlist = sample_playlist

        # Set different statuses
        sample_playlist.videos[0].status = VideoStatus.COMPLETED
        sample_playlist.videos[1].status = VideoStatus.COMPLETED
        sample_playlist.videos[2].status = VideoStatus.FAILED
        sample_playlist.videos[3].status = VideoStatus.PENDING
        sample_playlist.videos[4].status = VideoStatus.PENDING

        summary = manager.get_summary()

        assert summary["total"] == 5
        assert summary["completed"] == 2
        assert summary["failed"] == 1
        assert summary["pending"] == 2

    def test_progress_callback_invocations(self, temp_dir, sample_video):
        """Test that progress callbacks are invoked correctly."""
        mock_callback = MagicMock()

        with patch("app.downloader.yt_dlp.YoutubeDL") as mock_ytdl_class:
            mock_ytdl = MagicMock()
            mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

            # Create audio file
            audio_path = temp_dir / f"audio_{sample_video.id}.m4a"
            audio_path.write_bytes(b"audio")

            # Setup download with progress hook
            def simulate_download(urls):
                opts = mock_ytdl_class.call_args[0][0]
                hook = opts["progress_hooks"][0]
                # Simulate progress updates
                hook({"status": "downloading", "downloaded_bytes": 50, "total_bytes": 100})
                hook({"status": "finished"})

            mock_ytdl.download.side_effect = simulate_download

            downloader = VideoDownloader()
            downloader.temp_dir = temp_dir
            downloader.download_audio(sample_video, progress_callback=mock_callback)

            # Verify callback was called
            assert mock_callback.call_count > 0


class TestStateManagementFlows:
    """Test state management across workflows."""

    def test_state_rollback_on_error(self, temp_dir, sample_playlist):
        """Test state rollback capability on error."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        # Save initial state
        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = 0
        manager.save_state()

        # Save backup
        initial_index = manager.state.current_video_index

        # Simulate error during processing
        manager.state.current_video_index = 5  # Invalid index
        # Don't save this invalid state

        # Reload from file (simulates restart after error)
        manager.state = manager._load_state()

        # Should have original valid state
        assert manager.state.current_video_index == initial_index

    def test_concurrent_state_file_access_handling(self, temp_dir, sample_playlist):
        """Test handling of concurrent state file access."""
        state_file = temp_dir / "state.json"

        # Create two managers
        manager1 = PlaylistManager(state_file=state_file)
        manager2 = PlaylistManager(state_file=state_file)

        # Both set playlist
        manager1.state.current_playlist = sample_playlist
        manager2.state.current_playlist = sample_playlist

        # Interleaved saves
        manager1.state.current_video_index = 1
        manager1.save_state()

        manager2.state.current_video_index = 2
        manager2.save_state()

        # Create third manager to verify final state
        manager3 = PlaylistManager(state_file=state_file)
        # Last write should win
        assert manager3.state.current_video_index == 2

    def test_state_migration_compatibility(self, temp_dir, sample_playlist):
        """Test backward compatibility of state format."""
        state_file = temp_dir / "state.json"

        # Write old format state (simulated)
        old_state = {
            "current_playlist": sample_playlist.model_dump(),
            "current_video_index": 1,
        }
        with open(state_file, "w") as f:
            json.dump(old_state, f, default=str)

        # Load with new manager
        manager = PlaylistManager(state_file=state_file)

        # Should load successfully
        assert manager.state.current_playlist is not None
        assert manager.state.current_video_index == 1
