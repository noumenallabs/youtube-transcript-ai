"""Unit tests for playlist manager."""

import json
import pytest
from pathlib import Path

from app.playlist import PlaylistManager
from app.models import VideoStatus, AppState


class TestPlaylistManager:
    """Tests for PlaylistManager class."""

    @pytest.fixture
    def manager(self, test_settings, monkeypatch):
        """Create a PlaylistManager with test settings."""
        monkeypatch.setattr("config.settings", test_settings)
        return PlaylistManager(state_file=test_settings.STATE_FILE)

    def test_init_creates_empty_state(self, manager):
        """Test initialization with no existing state file."""
        assert manager.state is not None
        assert manager.state.current_playlist is None
        assert manager.state.current_video_index == 0

    def test_init_loads_existing_state(self, test_settings, state_file_with_data, monkeypatch):
        """Test initialization loads existing state file."""
        monkeypatch.setattr("config.settings", test_settings)
        manager = PlaylistManager(state_file=state_file_with_data)

        assert manager.state.current_playlist is not None
        assert manager.state.current_playlist.id == "test_playlist_789"
        assert manager.state.current_video_index == 0

    def test_init_with_corrupted_state_file(self, test_settings, temp_dir, monkeypatch):
        """Test initialization with corrupted state file."""
        monkeypatch.setattr("config.settings", test_settings)
        state_file = temp_dir / "corrupted_state.json"
        state_file.write_text("invalid json {")

        manager = PlaylistManager(state_file=state_file)

        # Should create fresh state
        assert manager.state.current_playlist is None

    def test_save_state(self, manager, sample_app_state):
        """Test saving state to file."""
        manager.state = sample_app_state
        manager.save_state()

        assert manager.state_file.exists()

        with open(manager.state_file) as f:
            data = json.load(f)

        assert data["current_playlist"]["id"] == sample_app_state.current_playlist.id

    def test_get_current_video(self, manager, sample_app_state):
        """Test getting current video."""
        manager.state = sample_app_state
        video = manager.get_current_video()

        assert video is not None
        assert video.id == sample_app_state.current_playlist.videos[0].id

    def test_get_current_video_no_playlist(self, manager):
        """Test getting current video with no playlist."""
        video = manager.get_current_video()
        assert video is None

    def test_mark_video_status(self, manager, sample_app_state):
        """Test marking video status."""
        manager.state = sample_app_state
        manager.mark_video_status(VideoStatus.DOWNLOADING)

        video = manager.get_current_video()
        assert video.status == VideoStatus.DOWNLOADING

    def test_mark_video_status_with_error(self, manager, sample_app_state):
        """Test marking video status with error."""
        manager.state = sample_app_state
        manager.mark_video_status(VideoStatus.FAILED, error="Test error")

        video = manager.get_current_video()
        assert video.status == VideoStatus.FAILED
        assert video.error == "Test error"

    def test_mark_video_completed(self, manager, sample_app_state, temp_dir):
        """Test marking video as completed."""
        manager.state = sample_app_state
        transcript_path = temp_dir / "transcript"
        manager.mark_video_completed(transcript_path)

        video = manager.get_current_video()
        assert video.status == VideoStatus.COMPLETED
        assert video.transcript_path == transcript_path

    def test_mark_video_failed(self, manager, sample_app_state):
        """Test marking video as failed."""
        manager.state = sample_app_state
        manager.mark_video_failed("Test error message")

        video = manager.get_current_video()
        assert video.status == VideoStatus.FAILED
        assert video.error == "Test error message"
        assert video.retry_count == 1

    def test_mark_video_failed_increments_retry_count(self, manager, sample_app_state):
        """Test that marking video as failed increments retry count."""
        manager.state = sample_app_state
        video = manager.get_current_video()
        initial_count = video.retry_count

        manager.mark_video_failed("Error 1")
        assert video.retry_count == initial_count + 1

        manager.mark_video_failed("Error 2")
        assert video.retry_count == initial_count + 2

    def test_move_to_next_video(self, manager, sample_app_state):
        """Test moving to next video."""
        manager.state = sample_app_state
        assert manager.state.current_video_index == 0

        has_more = manager.move_to_next_video()
        assert has_more is True
        assert manager.state.current_video_index == 1

        has_more = manager.move_to_next_video()
        assert has_more is False
        assert manager.state.current_video_index == 2

    def test_is_complete(self, manager, sample_app_state):
        """Test checking if processing is complete."""
        manager.state = sample_app_state
        assert manager.is_complete() is False

        manager.state.current_video_index = len(sample_app_state.current_playlist.videos)
        assert manager.is_complete() is True

    def test_is_complete_no_playlist(self, manager):
        """Test is_complete with no playlist."""
        assert manager.is_complete() is True

    def test_get_progress(self, manager, sample_app_state):
        """Test getting progress information."""
        manager.state = sample_app_state
        current, total = manager.get_progress()

        assert current == 0
        assert total == 2

        manager.move_to_next_video()
        current, total = manager.get_progress()
        assert current == 1

    def test_get_progress_no_playlist(self, manager):
        """Test getting progress with no playlist."""
        current, total = manager.get_progress()
        assert current == 0
        assert total == 0

    def test_get_summary(self, manager, sample_app_state):
        """Test getting processing summary."""
        manager.state = sample_app_state

        # Set different statuses
        sample_app_state.current_playlist.videos[0].status = VideoStatus.COMPLETED
        sample_app_state.current_playlist.videos[1].status = VideoStatus.PENDING

        summary = manager.get_summary()

        assert summary["total"] == 2
        assert summary["completed"] == 1
        assert summary["failed"] == 0
        assert summary["pending"] == 1

    def test_get_summary_with_failed_videos(self, manager, sample_app_state):
        """Test summary with failed videos."""
        manager.state = sample_app_state

        sample_app_state.current_playlist.videos[0].status = VideoStatus.COMPLETED
        sample_app_state.current_playlist.videos[1].status = VideoStatus.FAILED

        summary = manager.get_summary()

        assert summary["completed"] == 1
        assert summary["failed"] == 1
        assert summary["pending"] == 0

    def test_get_summary_no_playlist(self, manager):
        """Test summary with no playlist."""
        summary = manager.get_summary()

        assert summary["total"] == 0
        assert summary["completed"] == 0
        assert summary["failed"] == 0
        assert summary["pending"] == 0

    def test_reset(self, manager, sample_app_state):
        """Test resetting state."""
        manager.state = sample_app_state
        manager.save_state()

        assert manager.state_file.exists()

        manager.reset()

        assert manager.state.current_playlist is None
        assert manager.state.current_video_index == 0
        assert not manager.state_file.exists()

    def test_can_retry(self, manager, sample_video, test_settings):
        """Test checking if video can be retried."""
        video = sample_video
        video.retry_count = 0

        assert manager.can_retry(video) is True

        video.retry_count = test_settings.MAX_RETRIES - 1
        assert manager.can_retry(video) is True

        video.retry_count = test_settings.MAX_RETRIES
        assert manager.can_retry(video) is False

        video.retry_count = test_settings.MAX_RETRIES + 1
        assert manager.can_retry(video) is False

    def test_state_persistence_across_saves(self, manager, sample_app_state):
        """Test that state is correctly persisted across multiple saves."""
        manager.state = sample_app_state
        manager.save_state()

        # Modify state
        manager.mark_video_status(VideoStatus.DOWNLOADING)
        manager.save_state()

        # Load state again
        manager2 = PlaylistManager(state_file=manager.state_file)
        video = manager2.get_current_video()

        assert video.status == VideoStatus.DOWNLOADING

    def test_save_state_handles_path_objects(self, manager, sample_app_state, temp_dir):
        """Test that save_state handles Path objects correctly."""
        manager.state = sample_app_state
        video = manager.get_current_video()
        video.audio_path = temp_dir / "audio.m4a"
        video.transcript_path = temp_dir / "transcript"

        # Should not raise error
        manager.save_state()

        # Verify state can be loaded back
        with open(manager.state_file) as f:
            data = json.load(f)

        # Path objects should be converted to strings
        assert isinstance(data["current_playlist"]["videos"][0]["audio_path"], str)
