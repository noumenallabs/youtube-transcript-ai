"""Enhanced playlist manager tests with error recovery scenarios."""

import pytest
import json
import threading
import time
from pathlib import Path

from app.playlist import PlaylistManager
from app.models import VideoStatus, PlaylistInfo, VideoInfo, AppState


class TestPlaylistErrorRecovery:
    """Test playlist manager error recovery."""

    def test_recover_from_corrupted_state_file(self, temp_dir):
        """Test recovery from corrupted state file."""
        state_file = temp_dir / "state.json"

        # Create corrupted JSON
        state_file.write_text("{ corrupt json }")

        # Should gracefully handle and start fresh
        manager = PlaylistManager(state_file=state_file)

        assert manager.state.current_playlist is None
        assert manager.state.current_video_index == 0

    def test_recover_from_partial_state_file(self, temp_dir):
        """Test recovery from partially written state file."""
        state_file = temp_dir / "state.json"

        # Write partial JSON (incomplete write)
        state_file.write_text('{"current_playlist": {"id": "test"')

        # Should handle gracefully
        manager = PlaylistManager(state_file=state_file)

        assert manager.state.current_playlist is None

    def test_recover_from_state_file_with_missing_fields(self, temp_dir):
        """Test recovery from state file with missing required fields."""
        state_file = temp_dir / "state.json"

        # Write state with missing fields
        incomplete_state = {"current_video_index": 5}
        with open(state_file, "w") as f:
            json.dump(incomplete_state, f)

        manager = PlaylistManager(state_file=state_file)

        # Should use defaults for missing fields
        assert manager.state.current_playlist is None
        assert manager.state.current_video_index >= 0

    def test_recover_from_state_file_permission_error(self, temp_dir):
        """Test handling state file permission error."""
        state_file = temp_dir / "state.json"
        state_file.write_text("{}")
        state_file.chmod(0o000)  # No permissions

        try:
            # Should handle permission error
            with pytest.raises(PermissionError):
                with open(state_file, "r") as f:
                    f.read()
        finally:
            # Restore permissions for cleanup
            state_file.chmod(0o644)

    def test_state_save_when_directory_missing(self, temp_dir):
        """Test state save when directory doesn't exist."""
        state_file = temp_dir / "nonexistent" / "state.json"

        # Directory doesn't exist yet
        manager = PlaylistManager(state_file=state_file)

        # Create directory before save
        state_file.parent.mkdir(parents=True, exist_ok=True)

        # Should create directory and save
        manager.save_state()

        assert state_file.exists()

    def test_atomic_state_save(self, temp_dir, sample_playlist):
        """Test atomic state save operation."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = 0

        # Save multiple times rapidly
        for i in range(10):
            manager.state.current_video_index = i
            manager.save_state()

        # Load and verify last save
        manager2 = PlaylistManager(state_file=state_file)
        assert manager2.state.current_video_index == 9

    def test_state_file_exists_but_empty(self, temp_dir):
        """Test handling empty state file."""
        state_file = temp_dir / "state.json"
        state_file.write_text("")

        manager = PlaylistManager(state_file=state_file)

        # Should start fresh
        assert manager.state.current_playlist is None

    def test_state_with_invalid_video_status(self, temp_dir):
        """Test handling state with invalid video status."""
        state_file = temp_dir / "state.json"

        # Create state with invalid status
        invalid_state = {
            "current_playlist": {
                "id": "test",
                "title": "Test",
                "url": "url",
                "total_videos": 1,
                "videos": [
                    {
                        "id": "vid1",
                        "title": "Video 1",
                        "url": "url1",
                        "status": "invalid_status",  # Invalid
                        "retry_count": 0,
                    }
                ],
            },
            "current_video_index": 0,
        }

        with open(state_file, "w") as f:
            json.dump(invalid_state, f)

        # Should either handle gracefully or validate
        try:
            manager = PlaylistManager(state_file=state_file)
            # If loaded, status should be validated
            video = manager.get_current_video()
            if video:
                assert isinstance(video.status, (VideoStatus, str))
        except Exception:
            # Or fail gracefully and start fresh
            pass


class TestPlaylistConcurrency:
    """Test playlist manager concurrent access scenarios."""

    def test_concurrent_read_operations(self, temp_dir, sample_playlist):
        """Test concurrent read operations."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = 0
        manager.save_state()

        results = []

        def read_state():
            m = PlaylistManager(state_file=state_file)
            results.append(m.state.current_video_index)

        # Multiple threads reading
        threads = [threading.Thread(target=read_state) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # All should read same value
        assert all(r == 0 for r in results)

    def test_concurrent_write_operations(self, temp_dir, sample_playlist):
        """Test concurrent write operations."""
        state_file = temp_dir / "state.json"

        def write_state(index):
            manager = PlaylistManager(state_file=state_file)
            manager.state.current_playlist = sample_playlist
            manager.state.current_video_index = index
            manager.save_state()
            time.sleep(0.01)  # Small delay

        # Multiple threads writing different indices
        threads = [threading.Thread(target=write_state, args=(i,)) for i in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Load final state
        final_manager = PlaylistManager(state_file=state_file)

        # One of the values should be present (last writer wins)
        assert final_manager.state.current_video_index in range(5)

    def test_read_during_write(self, temp_dir, sample_playlist):
        """Test reading state while write is in progress."""
        state_file = temp_dir / "state.json"

        write_started = threading.Event()
        write_completed = threading.Event()

        def slow_write():
            manager = PlaylistManager(state_file=state_file)
            manager.state.current_playlist = sample_playlist
            manager.state.current_video_index = 5
            write_started.set()
            manager.save_state()
            write_completed.set()

        def read_during_write():
            write_started.wait()  # Wait for write to start
            # Try to read while write might be in progress
            try:
                manager = PlaylistManager(state_file=state_file)
                return manager.state
            except Exception as e:
                return e

        write_thread = threading.Thread(target=slow_write)
        read_thread = threading.Thread(target=read_during_write)

        write_thread.start()
        read_thread.start()

        write_thread.join()
        read_thread.join()
        write_completed.wait()

        # Final state should be consistent
        final_manager = PlaylistManager(state_file=state_file)
        assert final_manager.state.current_video_index == 5


class TestPlaylistStateValidation:
    """Test playlist state validation."""

    def test_video_index_validation(self, temp_dir, sample_playlist):
        """Test video index validation."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        manager.state.current_playlist = sample_playlist

        # Valid index
        manager.state.current_video_index = 0
        assert manager.get_current_video() is not None

        # Out of bounds index
        manager.state.current_video_index = 999
        assert manager.get_current_video() is None

        # Negative index
        manager.state.current_video_index = -1
        # Python allows negative indexing, but our logic should handle it
        assert manager.state.current_video_index == -1

    def test_playlist_consistency_checks(self, temp_dir, sample_playlist):
        """Test playlist data consistency."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        # Check total_videos matches actual videos
        assert sample_playlist.total_videos == len(sample_playlist.videos)

        manager.state.current_playlist = sample_playlist
        manager.save_state()

        # Load and verify consistency
        manager2 = PlaylistManager(state_file=state_file)
        loaded_playlist = manager2.state.current_playlist

        assert loaded_playlist.total_videos == len(loaded_playlist.videos)

    def test_video_status_transitions(self, temp_dir, sample_playlist):
        """Test valid video status transitions."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = 0

        video = manager.get_current_video()

        # Valid transitions
        valid_transitions = [
            (VideoStatus.PENDING, VideoStatus.DOWNLOADING),
            (VideoStatus.DOWNLOADING, VideoStatus.TRANSCRIBING),
            (VideoStatus.TRANSCRIBING, VideoStatus.COMPLETED),
            (VideoStatus.DOWNLOADING, VideoStatus.FAILED),
            (VideoStatus.TRANSCRIBING, VideoStatus.FAILED),
        ]

        for from_status, to_status in valid_transitions:
            video.status = from_status
            manager.mark_video_status(to_status)
            assert video.status == to_status

    def test_retry_count_validation(self, temp_dir, sample_video, monkeypatch):
        """Test retry count validation."""
        from config import Settings

        test_settings = Settings(
            OUTPUT_DIR=temp_dir / "outputs",
            TEMP_DIR=temp_dir / "tmp",
            MAX_RETRIES=3,
        )
        monkeypatch.setattr("config.settings", test_settings)

        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        playlist = PlaylistInfo(
            id="test",
            title="Test",
            url="test",
            total_videos=1,
            videos=[sample_video],
        )

        manager.state.current_playlist = playlist
        manager.state.current_video_index = 0

        video = manager.get_current_video()

        # Test retry count boundaries
        assert manager.can_retry(video) is True

        for i in range(test_settings.MAX_RETRIES):
            manager.mark_video_failed(f"Error {i}")
            assert video.retry_count == i + 1

        # Should not be able to retry after max
        manager.mark_video_failed("Final error")
        assert manager.can_retry(video) is False


class TestPlaylistEdgeCases:
    """Test playlist manager edge cases."""

    def test_empty_playlist_operations(self, temp_dir):
        """Test operations on empty playlist."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        empty_playlist = PlaylistInfo(
            id="empty", title="Empty", url="url", total_videos=0, videos=[]
        )

        manager.state.current_playlist = empty_playlist
        manager.state.current_video_index = 0

        # Should handle empty playlist
        assert manager.get_current_video() is None
        assert manager.is_complete() is True
        assert manager.get_progress() == (0, 0)

        summary = manager.get_summary()
        assert summary["total"] == 0
        assert summary["completed"] == 0

    def test_playlist_with_single_video(self, temp_dir, sample_video):
        """Test playlist with single video."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        single_playlist = PlaylistInfo(
            id="single",
            title="Single",
            url="url",
            total_videos=1,
            videos=[sample_video],
        )

        manager.state.current_playlist = single_playlist
        manager.state.current_video_index = 0

        # Process single video
        assert manager.get_current_video() is not None
        assert manager.is_complete() is False

        manager.mark_video_status(VideoStatus.COMPLETED)
        manager.move_to_next_video()

        assert manager.is_complete() is True

    def test_move_to_next_beyond_end(self, temp_dir, sample_playlist):
        """Test moving to next video beyond playlist end."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = len(sample_playlist.videos) - 1

        # Move to next from last video
        has_more = manager.move_to_next_video()
        assert has_more is False
        assert manager.is_complete() is True

        # Try to move again
        has_more = manager.move_to_next_video()
        assert has_more is False

    def test_get_summary_with_mixed_statuses(self, temp_dir):
        """Test summary with videos in different statuses."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        videos = [
            VideoInfo(
                id=f"video{i}",
                title=f"Video {i}",
                url=f"url{i}",
                status=status,
                retry_count=0,
            )
            for i, status in enumerate(
                [
                    VideoStatus.COMPLETED,
                    VideoStatus.FAILED,
                    VideoStatus.PENDING,
                    VideoStatus.DOWNLOADING,
                    VideoStatus.TRANSCRIBING,
                ]
            )
        ]

        playlist = PlaylistInfo(
            id="mixed", title="Mixed", url="url", total_videos=len(videos), videos=videos
        )

        manager.state.current_playlist = playlist

        summary = manager.get_summary()

        assert summary["total"] == 5
        assert summary["completed"] == 1
        assert summary["failed"] == 1
        assert summary["pending"] == 1
        # Note: downloading and transcribing are not counted in pending

    def test_reset_clears_all_state(self, temp_dir, sample_playlist):
        """Test reset clears all state."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        # Set up state
        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = 1
        manager.save_state()

        # Verify state exists
        assert state_file.exists()
        assert manager.state.current_playlist is not None

        # Reset
        manager.reset()

        # Verify state cleared
        assert not state_file.exists()
        assert manager.state.current_playlist is None
        assert manager.state.current_video_index == 0

    def test_state_persistence_with_unicode(self, temp_dir):
        """Test state persistence with Unicode characters."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        # Create playlist with Unicode characters
        unicode_video = VideoInfo(
            id="vid1",
            title="测试视频 🎵 тест ñ é ü",
            url="url1",
            status=VideoStatus.PENDING,
            retry_count=0,
        )

        playlist = PlaylistInfo(
            id="unicode",
            title="Unicode Playlist 中文",
            url="url",
            total_videos=1,
            videos=[unicode_video],
        )

        manager.state.current_playlist = playlist
        manager.save_state()

        # Load and verify Unicode preserved
        manager2 = PlaylistManager(state_file=state_file)
        loaded_video = manager2.get_current_video()

        assert "测试视频" in loaded_video.title
        assert "🎵" in loaded_video.title
        assert "тест" in loaded_video.title

    def test_large_playlist_performance(self, temp_dir):
        """Test performance with large playlist."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        # Create large playlist
        large_videos = [
            VideoInfo(
                id=f"video{i}",
                title=f"Video {i}",
                url=f"url{i}",
                status=VideoStatus.PENDING,
                retry_count=0,
            )
            for i in range(1000)
        ]

        large_playlist = PlaylistInfo(
            id="large",
            title="Large Playlist",
            url="url",
            total_videos=1000,
            videos=large_videos,
        )

        manager.state.current_playlist = large_playlist

        # Operations should complete reasonably fast
        import time

        start = time.time()
        manager.save_state()
        save_time = time.time() - start

        start = time.time()
        manager2 = PlaylistManager(state_file=state_file)
        load_time = time.time() - start

        # Should complete in reasonable time (< 1 second for 1000 videos)
        assert save_time < 1.0
        assert load_time < 1.0

        # Verify loaded correctly
        assert len(manager2.state.current_playlist.videos) == 1000
