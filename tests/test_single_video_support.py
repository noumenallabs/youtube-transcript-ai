"""
Comprehensive tests for single video URL support.

This test module covers the new functionality that allows users to pass
single YouTube video URLs (not just playlists) to the transcription tool.
Single videos are internally wrapped as single-item playlists for consistent
processing.
"""

import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.downloader import VideoDownloader
from app.models import VideoInfo, PlaylistInfo


class TestSingleVideoSupport:
    """Tests for single video URL support in get_playlist_info."""

    @pytest.fixture
    def downloader(self, test_settings, monkeypatch):
        """Create a VideoDownloader instance with test settings."""
        monkeypatch.setattr("config.settings", test_settings)
        return VideoDownloader()

    @pytest.fixture
    def mock_single_video_info(self):
        """Mock yt-dlp response for a single video (no 'entries' key)."""
        return {
            "id": "dQw4w9WgXcQ",
            "title": "Rick Astley - Never Gonna Give You Up",
            "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "webpage_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "duration": 212,
            "description": "Official music video",
            "upload_date": "20091025",
            "uploader": "Rick Astley",
            "view_count": 1000000000,
        }

    @pytest.fixture
    def mock_single_video_minimal(self):
        """Mock yt-dlp response with minimal fields."""
        return {
            "id": "abc123",
            "title": "Test Video",
        }

    # ========================================================================
    # Basic Single Video Detection Tests
    # ========================================================================

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_detected_correctly(
        self, mock_ytdl_class, downloader, mock_single_video_info
    ):
        """Test that single video URLs are detected correctly."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_single_video_info
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        playlist = downloader.get_playlist_info(url)

        # Verify it's detected as single video (no "entries" in mock data)
        assert isinstance(playlist, PlaylistInfo)
        assert playlist.total_videos == 1
        assert len(playlist.videos) == 1

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_wrapped_as_playlist(
        self, mock_ytdl_class, downloader, mock_single_video_info
    ):
        """Test that single video is wrapped as a single-item playlist."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_single_video_info
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        playlist = downloader.get_playlist_info(url)

        # Check playlist wrapper
        assert playlist.id == "dQw4w9WgXcQ"
        assert playlist.title == "Rick Astley - Never Gonna Give You Up"
        assert playlist.total_videos == 1
        assert len(playlist.videos) == 1

        # Check wrapped video
        video = playlist.videos[0]
        assert video.id == "dQw4w9WgXcQ"
        assert video.title == "Rick Astley - Never Gonna Give You Up"
        assert video.duration == 212

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_fields_populated_correctly(
        self, mock_ytdl_class, downloader, mock_single_video_info
    ):
        """Test that all VideoInfo fields are populated correctly."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_single_video_info
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        playlist = downloader.get_playlist_info(url)
        video = playlist.videos[0]

        # Verify all required fields
        assert video.id == "dQw4w9WgXcQ"
        assert video.title == "Rick Astley - Never Gonna Give You Up"
        assert video.url == url  # Should use the input URL
        assert video.duration == 212

    # ========================================================================
    # URL Format Tests
    # ========================================================================

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_watch_url_format(
        self, mock_ytdl_class, downloader, mock_single_video_info
    ):
        """Test standard watch URL format."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_single_video_info
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        playlist = downloader.get_playlist_info(url)

        assert playlist.total_videos == 1
        assert len(playlist.videos) == 1

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_short_url_format(
        self, mock_ytdl_class, downloader, mock_single_video_info
    ):
        """Test youtu.be short URL format."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_single_video_info
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://youtu.be/dQw4w9WgXcQ"
        playlist = downloader.get_playlist_info(url)

        assert playlist.total_videos == 1
        assert len(playlist.videos) == 1

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_with_timestamp(
        self, mock_ytdl_class, downloader, mock_single_video_info
    ):
        """Test URL with timestamp parameter."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_single_video_info
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=42s"
        playlist = downloader.get_playlist_info(url)

        assert playlist.total_videos == 1
        assert len(playlist.videos) == 1

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_with_shell_escapes(
        self, mock_ytdl_class, downloader, mock_single_video_info
    ):
        """Test URL with shell escape characters (from zsh auto-escape)."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_single_video_info
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        # URL with shell escapes
        escaped_url = "https://www.youtube.com/watch\\?v\\=dQw4w9WgXcQ"
        playlist = downloader.get_playlist_info(escaped_url)

        # Verify extract_info was called with unescaped URL
        call_args = mock_ytdl.extract_info.call_args
        called_url = call_args[0][0]
        assert "\\?" not in called_url
        assert "\\=" not in called_url
        assert "?" in called_url
        assert "=" in called_url

        assert playlist.total_videos == 1

    # ========================================================================
    # Edge Cases - Missing or Invalid Data
    # ========================================================================

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_missing_duration(
        self, mock_ytdl_class, downloader, mock_single_video_minimal
    ):
        """Test single video with missing duration field."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_single_video_minimal
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=abc123"
        playlist = downloader.get_playlist_info(url)
        video = playlist.videos[0]

        assert video.duration is None  # Should handle missing duration gracefully

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_zero_duration(self, mock_ytdl_class, downloader):
        """Test single video with zero duration."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = {
            "id": "zero123",
            "title": "Zero Duration Video",
            "duration": 0,
        }
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=zero123"
        playlist = downloader.get_playlist_info(url)
        video = playlist.videos[0]

        assert video.duration == 0

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_very_long_title(self, mock_ytdl_class, downloader):
        """Test single video with very long title (should be sanitized)."""
        long_title = "A" * 300  # 300 characters
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = {
            "id": "long123",
            "title": long_title,
            "duration": 100,
        }
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=long123"
        playlist = downloader.get_playlist_info(url)

        # Title should be truncated to 200 chars
        assert len(playlist.title) <= 200
        assert len(playlist.videos[0].title) <= 200

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_special_chars_in_title(self, mock_ytdl_class, downloader):
        """Test single video with special characters in title."""
        special_title = 'Video<>:"/\\|?*Title'
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = {
            "id": "special123",
            "title": special_title,
            "duration": 100,
        }
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=special123"
        playlist = downloader.get_playlist_info(url)

        # Title should be sanitized
        sanitized_title = playlist.videos[0].title
        assert "<" not in sanitized_title
        assert ">" not in sanitized_title
        assert ":" not in sanitized_title
        assert '"' not in sanitized_title
        assert "/" not in sanitized_title
        assert "\\" not in sanitized_title
        assert "|" not in sanitized_title
        assert "?" not in sanitized_title
        assert "*" not in sanitized_title

    # ========================================================================
    # Error Handling Tests
    # ========================================================================

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_private(self, mock_ytdl_class, downloader):
        """Test error handling for private video."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.side_effect = Exception(
            "Private video. Sign in if you have access."
        )
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=private123"
        with pytest.raises(Exception, match="Private video"):
            downloader.get_playlist_info(url)

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_unavailable(self, mock_ytdl_class, downloader):
        """Test error handling for unavailable video."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.side_effect = Exception(
            "Video unavailable. This video is no longer available."
        )
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=removed123"
        with pytest.raises(Exception, match="Video unavailable"):
            downloader.get_playlist_info(url)

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_age_restricted(self, mock_ytdl_class, downloader):
        """Test error handling for age-restricted video."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.side_effect = Exception("Sign in to confirm your age")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=age123"
        with pytest.raises(Exception, match="confirm your age"):
            downloader.get_playlist_info(url)

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_malformed_url(self, mock_ytdl_class, downloader):
        """Test error handling for malformed URL."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.side_effect = Exception("Invalid URL")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "not-a-valid-url"
        with pytest.raises(Exception, match="Invalid URL"):
            downloader.get_playlist_info(url)

    # ========================================================================
    # Backwards Compatibility Tests
    # ========================================================================

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_playlist_still_works_after_change(
        self, mock_ytdl_class, downloader, mock_yt_dlp_info
    ):
        """Test that regular playlists still work correctly after adding single video support."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_yt_dlp_info
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/playlist?list=PLtest123"
        playlist = downloader.get_playlist_info(url)

        # Should detect as playlist (has "entries" in mock_yt_dlp_info)
        assert playlist.total_videos == 2  # From mock_yt_dlp_info fixture
        assert len(playlist.videos) == 2

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_item_playlist_vs_single_video(self, mock_ytdl_class, downloader):
        """
        Test distinction between:
        1. Playlist URL that contains only one video
        2. Single video URL

        Both should work, but are detected differently.
        """
        mock_ytdl = MagicMock()

        # Playlist with one video (has "entries" key)
        playlist_with_one = {
            "id": "playlist123",
            "title": "Playlist With One Video",
            "entries": [
                {
                    "id": "video123",
                    "title": "The Only Video",
                    "url": "https://youtube.com/watch?v=video123",
                    "duration": 100,
                }
            ],
        }

        mock_ytdl.extract_info.return_value = playlist_with_one
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/playlist?list=playlist123"
        result = downloader.get_playlist_info(url)

        # Should be detected as playlist, not single video
        assert result.id == "playlist123"
        assert result.title == "Playlist With One Video"
        assert result.total_videos == 1
        assert len(result.videos) == 1

    # ========================================================================
    # Integration-Style Tests
    # ========================================================================

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_can_be_downloaded(
        self, mock_ytdl_class, downloader, mock_single_video_info, test_settings
    ):
        """Test that a single video can be extracted and prepared for download."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_single_video_info
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        playlist = downloader.get_playlist_info(url)

        # Verify the video can be passed to download_audio
        video = playlist.videos[0]
        assert isinstance(video, VideoInfo)
        assert video.url is not None
        assert video.id is not None

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_mixed_urls_in_sequence(self, mock_ytdl_class, downloader, mock_yt_dlp_info):
        """Test processing single video URL followed by playlist URL."""
        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        # First call: single video
        mock_ytdl.extract_info.return_value = {
            "id": "single123",
            "title": "Single Video",
            "duration": 100,
        }
        single_result = downloader.get_playlist_info(
            "https://www.youtube.com/watch?v=single123"
        )
        assert single_result.total_videos == 1

        # Second call: playlist
        mock_ytdl.extract_info.return_value = mock_yt_dlp_info
        playlist_result = downloader.get_playlist_info(
            "https://www.youtube.com/playlist?list=PLtest456"
        )
        assert playlist_result.total_videos == 2

    # ========================================================================
    # Logging Tests
    # ========================================================================

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_logging(
        self, mock_ytdl_class, downloader, mock_single_video_info, caplog
    ):
        """Test that single video detection is logged."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_single_video_info
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

        with caplog.at_level("INFO"):
            playlist = downloader.get_playlist_info(url)

        # Check that appropriate log messages are present
        log_messages = [record.message for record in caplog.records]
        assert any("Single video detected" in msg for msg in log_messages)
        assert any("Rick Astley" in msg for msg in log_messages)

    # ========================================================================
    # Return Type Consistency Tests
    # ========================================================================

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_return_type_consistency(
        self, mock_ytdl_class, downloader, mock_single_video_info, mock_yt_dlp_info
    ):
        """Test that both single video and playlist return same type."""
        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        # Single video
        mock_ytdl.extract_info.return_value = mock_single_video_info
        single_result = downloader.get_playlist_info(
            "https://www.youtube.com/watch?v=abc123"
        )

        # Playlist
        mock_ytdl.extract_info.return_value = mock_yt_dlp_info
        playlist_result = downloader.get_playlist_info(
            "https://www.youtube.com/playlist?list=PLtest789"
        )

        # Both should return PlaylistInfo
        assert type(single_result) == type(playlist_result)
        assert isinstance(single_result, PlaylistInfo)
        assert isinstance(playlist_result, PlaylistInfo)

        # Both should have same attributes
        assert hasattr(single_result, "id")
        assert hasattr(single_result, "title")
        assert hasattr(single_result, "url")
        assert hasattr(single_result, "total_videos")
        assert hasattr(single_result, "videos")

    # ========================================================================
    # Data Integrity Tests
    # ========================================================================

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_single_video_data_integrity(
        self, mock_ytdl_class, downloader, mock_single_video_info
    ):
        """Test that no data is lost or corrupted during wrapping."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_single_video_info
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        playlist = downloader.get_playlist_info(url)
        video = playlist.videos[0]

        # Verify data integrity
        assert video.id == mock_single_video_info["id"]
        # Title might be sanitized, but should be similar
        assert "Rick Astley" in video.title or "Never Gonna Give You Up" in video.title
        assert video.duration == mock_single_video_info["duration"]
        assert video.url == url


class TestSingleVideoSupportUpdatedTests:
    """
    Updated versions of existing tests that need to change due to
    new single video support behavior.
    """

    @pytest.fixture
    def downloader(self, test_settings, monkeypatch):
        """Create a VideoDownloader instance with test settings."""
        monkeypatch.setattr("config.settings", test_settings)
        return VideoDownloader()

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_get_playlist_info_accepts_single_video(self, mock_ytdl_class, downloader):
        """
        UPDATED TEST - Replaces test_get_playlist_info_single_video_raises_error

        Test that single video URLs are now ACCEPTED and wrapped as playlists.
        This is the new expected behavior.

        OLD BEHAVIOR: Raised ValueError("not a playlist")
        NEW BEHAVIOR: Wraps as single-item playlist
        """
        mock_ytdl = MagicMock()
        # Single video doesn't have "entries"
        mock_ytdl.extract_info.return_value = {
            "id": "single_video",
            "title": "Single Video",
            "duration": 180,
        }
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        url = "https://www.youtube.com/watch?v=single_video"

        # Should NOT raise error - should return single-item playlist
        playlist = downloader.get_playlist_info(url)

        assert isinstance(playlist, PlaylistInfo)
        assert playlist.id == "single_video"
        assert playlist.title == "Single Video"
        assert playlist.total_videos == 1
        assert len(playlist.videos) == 1
        assert playlist.videos[0].id == "single_video"
