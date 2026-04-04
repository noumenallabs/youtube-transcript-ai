"""Unit tests for data models."""

import pytest
from pathlib import Path

from app.models import VideoInfo, PlaylistInfo, VideoStatus, AppState


class TestVideoInfo:
    """Tests for VideoInfo model."""

    def test_video_info_creation(self):
        """Test creating a VideoInfo object."""
        video = VideoInfo(
            id="test123",
            title="Test Video",
            url="https://youtube.com/watch?v=test123",
            duration=300,
        )
        assert video.id == "test123"
        assert video.title == "Test Video"
        assert video.url == "https://youtube.com/watch?v=test123"
        assert video.duration == 300
        assert video.status == VideoStatus.PENDING
        assert video.error is None
        assert video.retry_count == 0

    def test_video_info_with_status(self):
        """Test creating VideoInfo with custom status."""
        video = VideoInfo(
            id="test123",
            title="Test Video",
            url="https://youtube.com/watch?v=test123",
            status=VideoStatus.COMPLETED,
        )
        assert video.status == VideoStatus.COMPLETED

    def test_video_info_with_paths(self):
        """Test VideoInfo with file paths."""
        audio_path = Path("/tmp/audio.m4a")
        transcript_path = Path("/tmp/transcript")

        video = VideoInfo(
            id="test123",
            title="Test Video",
            url="https://youtube.com/watch?v=test123",
            audio_path=audio_path,
            transcript_path=transcript_path,
        )
        assert video.audio_path == audio_path
        assert video.transcript_path == transcript_path

    def test_video_info_with_error(self):
        """Test VideoInfo with error."""
        video = VideoInfo(
            id="test123",
            title="Test Video",
            url="https://youtube.com/watch?v=test123",
            status=VideoStatus.FAILED,
            error="Download failed",
            retry_count=2,
        )
        assert video.status == VideoStatus.FAILED
        assert video.error == "Download failed"
        assert video.retry_count == 2

    def test_video_info_model_copy(self):
        """Test copying a VideoInfo object."""
        video1 = VideoInfo(
            id="test123",
            title="Test Video",
            url="https://youtube.com/watch?v=test123",
            duration=300,
        )
        video2 = video1.model_copy()

        assert video2.id == video1.id
        assert video2.title == video1.title
        assert video2 is not video1


class TestPlaylistInfo:
    """Tests for PlaylistInfo model."""

    def test_playlist_info_creation(self):
        """Test creating a PlaylistInfo object."""
        playlist = PlaylistInfo(
            id="playlist123",
            title="Test Playlist",
            url="https://youtube.com/playlist?list=playlist123",
            total_videos=5,
        )
        assert playlist.id == "playlist123"
        assert playlist.title == "Test Playlist"
        assert playlist.total_videos == 5
        assert len(playlist.videos) == 0

    def test_playlist_info_with_videos(self):
        """Test PlaylistInfo with videos."""
        videos = [
            VideoInfo(
                id=f"video{i}",
                title=f"Video {i}",
                url=f"https://youtube.com/watch?v=video{i}",
            )
            for i in range(3)
        ]

        playlist = PlaylistInfo(
            id="playlist123",
            title="Test Playlist",
            url="https://youtube.com/playlist?list=playlist123",
            total_videos=3,
            videos=videos,
        )
        assert len(playlist.videos) == 3
        assert playlist.videos[0].id == "video0"
        assert playlist.videos[2].id == "video2"


class TestVideoStatus:
    """Tests for VideoStatus enum."""

    def test_video_status_values(self):
        """Test VideoStatus enum values."""
        assert VideoStatus.PENDING == "pending"
        assert VideoStatus.DOWNLOADING == "downloading"
        assert VideoStatus.TRANSCRIBING == "transcribing"
        assert VideoStatus.COMPLETED == "completed"
        assert VideoStatus.FAILED == "failed"

    def test_video_status_string_representation(self):
        """Test VideoStatus string representation."""
        assert str(VideoStatus.PENDING) == "pending"
        assert VideoStatus.PENDING.value == "pending"


class TestAppState:
    """Tests for AppState model."""

    def test_app_state_creation_empty(self):
        """Test creating an empty AppState."""
        state = AppState()
        assert state.current_playlist is None
        assert state.current_video_index == 0

    def test_app_state_with_playlist(self, sample_playlist):
        """Test AppState with playlist."""
        state = AppState(current_playlist=sample_playlist, current_video_index=0)
        assert state.current_playlist is not None
        assert state.current_playlist.id == sample_playlist.id
        assert state.current_video_index == 0

    def test_get_current_video(self, sample_playlist):
        """Test getting current video."""
        state = AppState(current_playlist=sample_playlist, current_video_index=0)
        video = state.get_current_video()

        assert video is not None
        assert video.id == sample_playlist.videos[0].id

    def test_get_current_video_no_playlist(self):
        """Test getting current video with no playlist."""
        state = AppState()
        video = state.get_current_video()
        assert video is None

    def test_get_current_video_out_of_bounds(self, sample_playlist):
        """Test getting current video when index is out of bounds."""
        state = AppState(current_playlist=sample_playlist, current_video_index=10)
        video = state.get_current_video()
        assert video is None

    def test_move_to_next_video(self, sample_playlist):
        """Test moving to next video."""
        state = AppState(current_playlist=sample_playlist, current_video_index=0)

        # Should have more videos
        has_more = state.move_to_next_video()
        assert has_more is True
        assert state.current_video_index == 1

        # Should be at last video
        has_more = state.move_to_next_video()
        assert has_more is False
        assert state.current_video_index == 2

    def test_move_to_next_video_no_playlist(self):
        """Test moving to next video with no playlist."""
        state = AppState()
        has_more = state.move_to_next_video()
        assert has_more is False
        assert state.current_video_index == 1

    def test_is_complete_empty_state(self):
        """Test is_complete with empty state."""
        state = AppState()
        assert state.is_complete() is True

    def test_is_complete_in_progress(self, sample_playlist):
        """Test is_complete when processing."""
        state = AppState(current_playlist=sample_playlist, current_video_index=0)
        assert state.is_complete() is False

    def test_is_complete_at_end(self, sample_playlist):
        """Test is_complete at end of playlist."""
        state = AppState(
            current_playlist=sample_playlist,
            current_video_index=len(sample_playlist.videos),
        )
        assert state.is_complete() is True

    def test_is_complete_past_end(self, sample_playlist):
        """Test is_complete past end of playlist."""
        state = AppState(current_playlist=sample_playlist, current_video_index=100)
        assert state.is_complete() is True
"""Enhanced unit tests for data models with validation tests."""

import pytest
from pathlib import Path
from pydantic import ValidationError

from app.models import VideoInfo, PlaylistInfo, VideoStatus, AppState


class TestVideoInfoValidation:
    """Tests for VideoInfo model validation."""

    def test_video_info_missing_required_fields(self):
        """Test VideoInfo validation with missing required fields."""
        with pytest.raises(ValidationError) as exc_info:
            VideoInfo()

        errors = exc_info.value.errors()
        error_fields = {error["loc"][0] for error in errors}
        assert "id" in error_fields
        assert "title" in error_fields
        assert "url" in error_fields

    def test_video_info_missing_id(self):
        """Test VideoInfo validation without id."""
        with pytest.raises(ValidationError) as exc_info:
            VideoInfo(title="Test", url="https://youtube.com/watch?v=test")

        errors = exc_info.value.errors()
        assert any(error["loc"][0] == "id" for error in errors)

    def test_video_info_missing_title(self):
        """Test VideoInfo validation without title."""
        with pytest.raises(ValidationError) as exc_info:
            VideoInfo(id="test123", url="https://youtube.com/watch?v=test")

        errors = exc_info.value.errors()
        assert any(error["loc"][0] == "title" for error in errors)

    def test_video_info_missing_url(self):
        """Test VideoInfo validation without url."""
        with pytest.raises(ValidationError) as exc_info:
            VideoInfo(id="test123", title="Test Video")

        errors = exc_info.value.errors()
        assert any(error["loc"][0] == "url" for error in errors)

    def test_video_info_invalid_status_value(self):
        """Test VideoInfo with invalid status value."""
        with pytest.raises(ValidationError):
            VideoInfo(
                id="test123",
                title="Test",
                url="https://youtube.com/watch?v=test",
                status="invalid_status",
            )

    def test_video_info_invalid_duration_type(self):
        """Test VideoInfo with invalid duration type."""
        with pytest.raises(ValidationError):
            VideoInfo(
                id="test123",
                title="Test",
                url="https://youtube.com/watch?v=test",
                duration="not_a_number",
            )

    def test_video_info_invalid_retry_count_type(self):
        """Test VideoInfo with invalid retry_count type."""
        with pytest.raises(ValidationError):
            VideoInfo(
                id="test123",
                title="Test",
                url="https://youtube.com/watch?v=test",
                retry_count="not_a_number",
            )

    def test_video_info_negative_duration(self):
        """Test VideoInfo with negative duration."""
        # Pydantic will accept negative integers if no validator prevents it
        video = VideoInfo(
            id="test123",
            title="Test",
            url="https://youtube.com/watch?v=test",
            duration=-10,
        )
        assert video.duration == -10

    def test_video_info_negative_retry_count(self):
        """Test VideoInfo with negative retry_count."""
        video = VideoInfo(
            id="test123",
            title="Test",
            url="https://youtube.com/watch?v=test",
            retry_count=-1,
        )
        assert video.retry_count == -1

    def test_video_info_zero_duration(self):
        """Test VideoInfo with zero duration."""
        video = VideoInfo(
            id="test123",
            title="Test",
            url="https://youtube.com/watch?v=test",
            duration=0,
        )
        assert video.duration == 0

    def test_video_info_none_duration(self):
        """Test VideoInfo with None duration."""
        video = VideoInfo(
            id="test123",
            title="Test",
            url="https://youtube.com/watch?v=test",
            duration=None,
        )
        assert video.duration is None

    def test_video_info_empty_string_fields(self):
        """Test VideoInfo with empty string fields."""
        video = VideoInfo(
            id="",
            title="",
            url="",
        )
        assert video.id == ""
        assert video.title == ""
        assert video.url == ""

    def test_video_info_whitespace_fields(self):
        """Test VideoInfo with whitespace in fields."""
        video = VideoInfo(
            id="  test123  ",
            title="  Test Video  ",
            url="  https://youtube.com/watch?v=test  ",
        )
        assert video.id == "  test123  "
        assert video.title == "  Test Video  "


class TestPlaylistInfoValidation:
    """Tests for PlaylistInfo model validation."""

    def test_playlist_info_missing_required_fields(self):
        """Test PlaylistInfo validation with missing required fields."""
        with pytest.raises(ValidationError) as exc_info:
            PlaylistInfo()

        errors = exc_info.value.errors()
        error_fields = {error["loc"][0] for error in errors}
        assert "id" in error_fields
        assert "title" in error_fields
        assert "url" in error_fields
        assert "total_videos" in error_fields

    def test_playlist_info_invalid_total_videos_type(self):
        """Test PlaylistInfo with invalid total_videos type."""
        with pytest.raises(ValidationError):
            PlaylistInfo(
                id="playlist123",
                title="Test",
                url="https://youtube.com/playlist?list=test",
                total_videos="not_a_number",
            )

    def test_playlist_info_invalid_videos_type(self):
        """Test PlaylistInfo with invalid videos type."""
        with pytest.raises(ValidationError):
            PlaylistInfo(
                id="playlist123",
                title="Test",
                url="https://youtube.com/playlist?list=test",
                total_videos=5,
                videos="not_a_list",
            )

    def test_playlist_info_negative_total_videos(self):
        """Test PlaylistInfo with negative total_videos."""
        playlist = PlaylistInfo(
            id="playlist123",
            title="Test",
            url="https://youtube.com/playlist?list=test",
            total_videos=-1,
        )
        assert playlist.total_videos == -1

    def test_playlist_info_zero_total_videos(self):
        """Test PlaylistInfo with zero total_videos."""
        playlist = PlaylistInfo(
            id="playlist123",
            title="Test",
            url="https://youtube.com/playlist?list=test",
            total_videos=0,
        )
        assert playlist.total_videos == 0

    def test_playlist_info_mismatched_total_and_video_count(self):
        """Test PlaylistInfo with mismatched total_videos and actual count."""
        videos = [
            VideoInfo(id=f"v{i}", title=f"Video {i}", url=f"https://youtube.com/watch?v=v{i}")
            for i in range(3)
        ]
        playlist = PlaylistInfo(
            id="playlist123",
            title="Test",
            url="https://youtube.com/playlist?list=test",
            total_videos=10,  # Says 10 but has 3
            videos=videos,
        )
        assert playlist.total_videos == 10
        assert len(playlist.videos) == 3


class TestAppStateValidation:
    """Tests for AppState model validation."""

    def test_app_state_invalid_video_index_type(self):
        """Test AppState with invalid current_video_index type."""
        with pytest.raises(ValidationError):
            AppState(current_video_index="not_a_number")

    def test_app_state_invalid_playlist_type(self):
        """Test AppState with invalid current_playlist type."""
        with pytest.raises(ValidationError):
            AppState(current_playlist="not_a_playlist")

    def test_app_state_negative_video_index(self):
        """Test AppState with negative video index."""
        state = AppState(current_video_index=-1)
        assert state.current_video_index == -1

    def test_app_state_large_video_index(self):
        """Test AppState with very large video index."""
        state = AppState(current_video_index=999999)
        assert state.current_video_index == 999999


class TestVideoInfoEdgeCases:
    """Test VideoInfo edge cases."""

    def test_video_info_very_long_id(self):
        """Test VideoInfo with very long id."""
        long_id = "x" * 10000
        video = VideoInfo(
            id=long_id,
            title="Test",
            url="https://youtube.com/watch?v=test",
        )
        assert video.id == long_id

    def test_video_info_very_long_title(self):
        """Test VideoInfo with very long title."""
        long_title = "x" * 10000
        video = VideoInfo(
            id="test123",
            title=long_title,
            url="https://youtube.com/watch?v=test",
        )
        assert video.title == long_title

    def test_video_info_unicode_characters(self):
        """Test VideoInfo with unicode characters."""
        video = VideoInfo(
            id="test123",
            title="Test 日本語 中文 한국어 🎵",
            url="https://youtube.com/watch?v=test",
        )
        assert video.title == "Test 日本語 中文 한국어 🎵"

    def test_video_info_special_characters_in_title(self):
        """Test VideoInfo with special characters in title."""
        video = VideoInfo(
            id="test123",
            title="Test: Video | Part 1 <HD> [Official]",
            url="https://youtube.com/watch?v=test",
        )
        assert ":" in video.title
        assert "|" in video.title
        assert "<" in video.title
        assert ">" in video.title
        assert "[" in video.title
        assert "]" in video.title

    def test_video_info_very_large_duration(self):
        """Test VideoInfo with very large duration."""
        video = VideoInfo(
            id="test123",
            title="Test",
            url="https://youtube.com/watch?v=test",
            duration=999999999,
        )
        assert video.duration == 999999999

    def test_video_info_all_status_transitions(self):
        """Test VideoInfo status transitions."""
        video = VideoInfo(
            id="test123",
            title="Test",
            url="https://youtube.com/watch?v=test",
        )

        assert video.status == VideoStatus.PENDING

        video.status = VideoStatus.DOWNLOADING
        assert video.status == VideoStatus.DOWNLOADING

        video.status = VideoStatus.TRANSCRIBING
        assert video.status == VideoStatus.TRANSCRIBING

        video.status = VideoStatus.COMPLETED
        assert video.status == VideoStatus.COMPLETED

    def test_video_info_failed_status_with_error(self):
        """Test VideoInfo failed status with error message."""
        video = VideoInfo(
            id="test123",
            title="Test",
            url="https://youtube.com/watch?v=test",
            status=VideoStatus.FAILED,
            error="Network timeout",
        )
        assert video.status == VideoStatus.FAILED
        assert video.error == "Network timeout"

    def test_video_info_model_dump_json(self):
        """Test VideoInfo serialization to JSON."""
        video = VideoInfo(
            id="test123",
            title="Test Video",
            url="https://youtube.com/watch?v=test",
            duration=300,
            status=VideoStatus.COMPLETED,
        )

        json_str = video.model_dump_json()
        assert "test123" in json_str
        assert "Test Video" in json_str
        assert "completed" in json_str

    def test_video_info_model_validate_dict(self):
        """Test VideoInfo validation from dictionary."""
        data = {
            "id": "test123",
            "title": "Test Video",
            "url": "https://youtube.com/watch?v=test",
            "duration": 300,
            "status": "pending",
        }

        video = VideoInfo.model_validate(data)
        assert video.id == "test123"
        assert video.title == "Test Video"
        assert video.status == VideoStatus.PENDING


class TestPlaylistInfoEdgeCases:
    """Test PlaylistInfo edge cases."""

    def test_playlist_info_empty_videos_list(self):
        """Test PlaylistInfo with empty videos list."""
        playlist = PlaylistInfo(
            id="playlist123",
            title="Empty Playlist",
            url="https://youtube.com/playlist?list=test",
            total_videos=0,
            videos=[],
        )
        assert len(playlist.videos) == 0

    def test_playlist_info_large_video_list(self):
        """Test PlaylistInfo with large number of videos."""
        videos = [
            VideoInfo(id=f"v{i}", title=f"Video {i}", url=f"https://youtube.com/watch?v=v{i}")
            for i in range(1000)
        ]
        playlist = PlaylistInfo(
            id="playlist123",
            title="Large Playlist",
            url="https://youtube.com/playlist?list=test",
            total_videos=1000,
            videos=videos,
        )
        assert len(playlist.videos) == 1000

    def test_playlist_info_unicode_title(self):
        """Test PlaylistInfo with unicode in title."""
        playlist = PlaylistInfo(
            id="playlist123",
            title="プレイリスト 播放列表 재생목록",
            url="https://youtube.com/playlist?list=test",
            total_videos=5,
        )
        assert "プレイリスト" in playlist.title


class TestAppStateEdgeCases:
    """Test AppState edge cases."""

    def test_app_state_get_current_video_boundary(self, sample_playlist):
        """Test get_current_video at exact boundary."""
        state = AppState(
            current_playlist=sample_playlist,
            current_video_index=len(sample_playlist.videos) - 1,
        )
        video = state.get_current_video()
        assert video is not None
        assert video.id == sample_playlist.videos[-1].id

    def test_app_state_move_to_next_video_progression(self, sample_playlist):
        """Test complete video progression."""
        state = AppState(current_playlist=sample_playlist, current_video_index=0)

        # Start at first video
        assert state.current_video_index == 0
        assert not state.is_complete()

        # Move through all videos
        for i in range(len(sample_playlist.videos) - 1):
            has_more = state.move_to_next_video()
            assert has_more is True
            assert state.current_video_index == i + 1

        # Move past last video
        has_more = state.move_to_next_video()
        assert has_more is False
        assert state.is_complete()

    def test_app_state_serialization(self, sample_playlist):
        """Test AppState serialization and deserialization."""
        state1 = AppState(current_playlist=sample_playlist, current_video_index=1)

        # Serialize
        data = state1.model_dump()

        # Deserialize
        state2 = AppState.model_validate(data)

        assert state2.current_video_index == state1.current_video_index
        assert state2.current_playlist.id == state1.current_playlist.id

    def test_app_state_empty_playlist(self):
        """Test AppState with empty playlist."""
        playlist = PlaylistInfo(
            id="empty",
            title="Empty",
            url="https://youtube.com/playlist?list=empty",
            total_videos=0,
            videos=[],
        )
        state = AppState(current_playlist=playlist, current_video_index=0)

        assert state.get_current_video() is None
        assert state.is_complete() is True
        assert state.move_to_next_video() is False
