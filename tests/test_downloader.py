"""Unit tests for video downloader."""

import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch, call

from app.downloader import VideoDownloader
from app.models import VideoInfo


class TestVideoDownloader:
    """Tests for VideoDownloader class."""

    @pytest.fixture
    def downloader(self, test_settings, monkeypatch):
        """Create a VideoDownloader instance with test settings."""
        monkeypatch.setattr("app.downloader.settings", test_settings)
        return VideoDownloader()

    def test_init_creates_temp_dir(self, downloader, test_settings):
        """Test that initialization creates temp directory."""
        assert test_settings.TEMP_DIR.exists()
        assert test_settings.TEMP_DIR.is_dir()

    def test_sanitize_filename_removes_invalid_chars(self):
        """Test filename sanitization."""
        filename = 'Test<>:"/\\|?*Video'
        sanitized = VideoDownloader._sanitize_filename(filename)
        assert "<" not in sanitized
        assert ">" not in sanitized
        assert ":" not in sanitized
        assert '"' not in sanitized
        assert "/" not in sanitized
        assert "\\" not in sanitized
        assert "|" not in sanitized
        assert "?" not in sanitized
        assert "*" not in sanitized

    def test_sanitize_filename_limits_length(self):
        """Test filename length limitation."""
        filename = "a" * 300
        sanitized = VideoDownloader._sanitize_filename(filename)
        assert len(sanitized) <= 200

    def test_sanitize_filename_strips_whitespace(self):
        """Test filename whitespace stripping."""
        filename = "  Test Video  "
        sanitized = VideoDownloader._sanitize_filename(filename)
        assert sanitized == "Test Video"

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_get_playlist_info_success(self, mock_ytdl_class, downloader, mock_yt_dlp_info):
        """Test successful playlist info extraction."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_yt_dlp_info
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        playlist_url = "https://www.youtube.com/playlist?list=test_playlist_789"
        playlist = downloader.get_playlist_info(playlist_url)

        assert playlist.id == "test_playlist_789"
        assert playlist.title == "Test Playlist"
        assert playlist.total_videos == 2
        assert len(playlist.videos) == 2
        assert playlist.videos[0].id == "test_video_123"
        assert playlist.videos[1].id == "test_video_456"

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_get_playlist_info_removes_shell_escapes(self, mock_ytdl_class, downloader, mock_yt_dlp_info):
        """Test URL shell escape removal."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_yt_dlp_info
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        # URL with shell escapes
        escaped_url = "https://www.youtube.com/playlist\\?list\\=test_playlist_789"
        playlist = downloader.get_playlist_info(escaped_url)

        # Check that extract_info was called with unescaped URL
        call_args = mock_ytdl.extract_info.call_args
        called_url = call_args[0][0]
        assert "\\?" not in called_url
        assert "\\=" not in called_url
        assert "?" in called_url
        assert "=" in called_url

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_get_playlist_info_accepts_single_video(self, mock_ytdl_class, downloader):
        """Test that single video URLs are now accepted and wrapped as playlists."""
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

        assert playlist.id == "single_video"
        assert playlist.title == "Single Video"
        assert playlist.total_videos == 1
        assert len(playlist.videos) == 1
        assert playlist.videos[0].id == "single_video"

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_get_playlist_info_skips_unavailable_videos(self, mock_ytdl_class, downloader):
        """Test that unavailable videos are skipped."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = {
            "id": "playlist123",
            "title": "Test Playlist",
            "entries": [
                {
                    "id": "video1",
                    "title": "Video 1",
                    "url": "https://youtube.com/watch?v=video1",
                    "duration": 100,
                },
                None,  # Unavailable video
                {
                    "id": "video2",
                    "title": "Video 2",
                    "url": "https://youtube.com/watch?v=video2",
                    "duration": 200,
                },
            ],
        }
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        playlist = downloader.get_playlist_info("https://youtube.com/playlist?list=playlist123")

        assert len(playlist.videos) == 2
        assert playlist.videos[0].id == "video1"
        assert playlist.videos[1].id == "video2"

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_get_playlist_info_extraction_failure(self, mock_ytdl_class, downloader):
        """Test handling of extraction failure."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.side_effect = Exception("Network error")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(Exception, match="Network error"):
            downloader.get_playlist_info("https://youtube.com/playlist?list=bad_playlist")

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_download_audio_success(self, mock_ytdl_class, downloader, sample_video, test_settings):
        """Test successful audio download."""
        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        # Create the expected output file
        expected_path = test_settings.TEMP_DIR / f"audio_{sample_video.id}.{test_settings.AUDIO_FORMAT}"
        expected_path.write_bytes(b"fake audio")

        audio_path = downloader.download_audio(sample_video)

        assert audio_path == expected_path
        assert audio_path.exists()
        mock_ytdl.download.assert_called_once_with([sample_video.url])

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_download_audio_with_progress_callback(self, mock_ytdl_class, downloader, sample_video, test_settings):
        """Test audio download with progress callback."""
        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl
        mock_callback = MagicMock()

        # Create the expected output file
        expected_path = test_settings.TEMP_DIR / f"audio_{sample_video.id}.{test_settings.AUDIO_FORMAT}"
        expected_path.write_bytes(b"fake audio")

        # Simulate progress hook being called
        def mock_download(urls):
            # Get the progress hook from the opts
            opts = mock_ytdl_class.call_args[0][0]
            progress_hook = opts["progress_hooks"][0]
            progress_hook({"status": "downloading", "downloaded_bytes": 50, "total_bytes": 100})

        mock_ytdl.download.side_effect = mock_download

        audio_path = downloader.download_audio(sample_video, progress_callback=mock_callback)

        assert audio_path == expected_path
        mock_callback.assert_called()

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_download_audio_file_not_found(self, mock_ytdl_class, downloader, sample_video):
        """Test error when downloaded file doesn't exist."""
        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(FileNotFoundError, match="Downloaded file not found"):
            downloader.download_audio(sample_video)

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_download_audio_download_failure(self, mock_ytdl_class, downloader, sample_video):
        """Test handling of download failure."""
        mock_ytdl = MagicMock()
        mock_ytdl.download.side_effect = Exception("Download failed")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(Exception, match="Download failed"):
            downloader.download_audio(sample_video)

    def test_download_audio_respects_audio_format(self, downloader, sample_video, test_settings):
        """Test that audio format from settings is used."""
        with patch("app.downloader.yt_dlp.YoutubeDL") as mock_ytdl_class:
            mock_ytdl = MagicMock()
            mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

            # Create output file
            expected_path = test_settings.TEMP_DIR / f"audio_{sample_video.id}.{test_settings.AUDIO_FORMAT}"
            expected_path.write_bytes(b"fake audio")

            audio_path = downloader.download_audio(sample_video)

            # Check that postprocessor has correct format
            opts = mock_ytdl_class.call_args[0][0]
            postprocessor = opts["postprocessors"][0]
            assert postprocessor["preferredcodec"] == test_settings.AUDIO_FORMAT
            assert postprocessor["preferredquality"] == test_settings.AUDIO_QUALITY
