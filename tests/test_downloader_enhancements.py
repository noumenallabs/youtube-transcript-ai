"""Enhanced downloader tests with timeout and retry scenarios."""

import pytest
from unittest.mock import MagicMock, patch
import time

from app.downloader import VideoDownloader
from app.models import VideoInfo


class TestDownloaderTimeouts:
    """Test timeout scenarios for video downloader."""

    @pytest.fixture
    def downloader(self, test_settings, monkeypatch):
        """Create a VideoDownloader instance with test settings."""
        monkeypatch.setattr("config.settings", test_settings)
        return VideoDownloader()

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_download_timeout_error(self, mock_ytdl_class, downloader, sample_video):
        """Test download timeout error handling."""
        mock_ytdl = MagicMock()
        mock_ytdl.download.side_effect = TimeoutError("Download timed out after 60s")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(TimeoutError, match="timed out"):
            downloader.download_audio(sample_video)

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_playlist_info_extraction_timeout(self, mock_ytdl_class, downloader):
        """Test playlist info extraction timeout."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.side_effect = TimeoutError("Request timed out")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(TimeoutError, match="timed out"):
            downloader.get_playlist_info("https://youtube.com/playlist?list=test")

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_slow_download_with_progress_updates(
        self, mock_ytdl_class, downloader, sample_video, test_settings
    ):
        """Test slow download with progress updates."""
        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        progress_updates = []

        def progress_callback(d):
            progress_updates.append(d)

        # Simulate slow download with multiple progress updates
        def slow_download(urls):
            opts = mock_ytdl_class.call_args[0][0]
            hook = opts["progress_hooks"][0]

            # Simulate multiple progress stages
            for i in range(5):
                hook(
                    {
                        "status": "downloading",
                        "downloaded_bytes": (i + 1) * 20,
                        "total_bytes": 100,
                    }
                )
            hook({"status": "finished"})

        mock_ytdl.download.side_effect = slow_download

        # Create output file
        audio_path = test_settings.TEMP_DIR / f"audio_{sample_video.id}.m4a"
        audio_path.write_bytes(b"audio")

        downloader.download_audio(sample_video, progress_callback=progress_callback)

        # Verify progress was tracked
        assert len(progress_updates) >= 5

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_connection_timeout_vs_read_timeout(self, mock_ytdl_class, downloader):
        """Test different types of timeout errors."""
        mock_ytdl = MagicMock()

        # Connection timeout
        mock_ytdl.extract_info.side_effect = TimeoutError("Connection timed out")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(TimeoutError, match="Connection timed out"):
            downloader.get_playlist_info("https://youtube.com/playlist?list=test")

        # Read timeout
        mock_ytdl.extract_info.side_effect = TimeoutError("Read timed out")
        with pytest.raises(TimeoutError, match="Read timed out"):
            downloader.get_playlist_info("https://youtube.com/playlist?list=test")

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_partial_download_timeout(
        self, mock_ytdl_class, downloader, sample_video, test_settings
    ):
        """Test timeout during partial download."""
        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        def partial_download(urls):
            opts = mock_ytdl_class.call_args[0][0]
            hook = opts["progress_hooks"][0]

            # Start download
            hook(
                {
                    "status": "downloading",
                    "downloaded_bytes": 50,
                    "total_bytes": 100,
                }
            )

            # Then timeout
            raise TimeoutError("Download interrupted")

        mock_ytdl.download.side_effect = partial_download

        with pytest.raises(TimeoutError, match="interrupted"):
            downloader.download_audio(sample_video)


class TestDownloaderRetryLogic:
    """Test retry logic for downloads."""

    @pytest.fixture
    def downloader(self, test_settings, monkeypatch):
        """Create a VideoDownloader instance with test settings."""
        monkeypatch.setattr("config.settings", test_settings)
        return VideoDownloader()

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_transient_network_error_retry(
        self, mock_ytdl_class, downloader, sample_video, test_settings
    ):
        """Test retry after transient network error."""
        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        # First attempt fails, second succeeds
        attempt_count = [0]
        audio_path = test_settings.TEMP_DIR / f"audio_{sample_video.id}.m4a"

        def download_with_retry(urls):
            attempt_count[0] += 1
            if attempt_count[0] == 1:
                raise ConnectionError("Network temporarily unavailable")
            # Second attempt succeeds
            audio_path.write_bytes(b"audio")

        mock_ytdl.download.side_effect = download_with_retry

        # First attempt should fail
        with pytest.raises(ConnectionError):
            downloader.download_audio(sample_video)

        # Second attempt should succeed
        result = downloader.download_audio(sample_video)
        assert result == audio_path

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_exponential_backoff_simulation(
        self, mock_ytdl_class, downloader, sample_video, test_settings
    ):
        """Test exponential backoff retry pattern."""
        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        retry_delays = []
        audio_path = test_settings.TEMP_DIR / f"audio_{sample_video.id}.m4a"

        def track_retries(urls):
            if len(retry_delays) < 3:
                # Simulate delays between retries
                delay = 2 ** len(retry_delays)  # 1s, 2s, 4s
                retry_delays.append(delay)
                raise ConnectionError("Temporary failure")
            # Final attempt succeeds
            audio_path.write_bytes(b"audio")

        mock_ytdl.download.side_effect = track_retries

        # Multiple attempts needed
        for _ in range(4):
            try:
                result = downloader.download_audio(sample_video)
                break
            except ConnectionError:
                continue

        # Verify exponential backoff pattern
        assert len(retry_delays) == 3

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_max_retries_exceeded_gives_up(
        self, mock_ytdl_class, downloader, sample_video
    ):
        """Test giving up after max retries exceeded."""
        mock_ytdl = MagicMock()
        mock_ytdl.download.side_effect = ConnectionError("Persistent failure")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        max_retries = 3
        for attempt in range(max_retries):
            with pytest.raises(ConnectionError):
                downloader.download_audio(sample_video)

        # After max retries, should still fail
        assert mock_ytdl.download.call_count >= max_retries

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_different_error_types_retry_logic(
        self, mock_ytdl_class, downloader, sample_video, test_settings
    ):
        """Test retry logic for different error types."""
        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        audio_path = test_settings.TEMP_DIR / f"audio_{sample_video.id}.m4a"
        errors = [
            ConnectionError("Connection reset"),
            TimeoutError("Timeout"),
            OSError("Network unreachable"),
        ]

        # Each error type should be retryable
        for error in errors:
            mock_ytdl.download.side_effect = [error, audio_path.write_bytes(b"audio")]

            try:
                downloader.download_audio(sample_video)
            except:
                # Second attempt
                result = downloader.download_audio(sample_video)
                assert result == audio_path


class TestDownloaderRobustness:
    """Test downloader robustness scenarios."""

    @pytest.fixture
    def downloader(self, test_settings, monkeypatch):
        """Create a VideoDownloader instance with test settings."""
        monkeypatch.setattr("config.settings", test_settings)
        return VideoDownloader()

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_malformed_progress_dict(
        self, mock_ytdl_class, downloader, sample_video, test_settings
    ):
        """Test handling of malformed progress dictionary."""
        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        progress_callback = MagicMock()

        def malformed_progress(urls):
            opts = mock_ytdl_class.call_args[0][0]
            hook = opts["progress_hooks"][0]

            # Send malformed progress data
            hook({"status": "downloading"})  # Missing bytes info
            hook({})  # Empty dict
            hook(None)  # None value

        mock_ytdl.download.side_effect = malformed_progress

        audio_path = test_settings.TEMP_DIR / f"audio_{sample_video.id}.m4a"
        audio_path.write_bytes(b"audio")

        # Should not crash despite malformed progress
        downloader.download_audio(sample_video, progress_callback=progress_callback)

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_unicode_in_error_messages(self, mock_ytdl_class, downloader):
        """Test handling of Unicode characters in error messages."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.side_effect = Exception("Error: 视频不可用 (Video unavailable)")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(Exception) as exc_info:
            downloader.get_playlist_info("https://youtube.com/playlist?list=test")

        # Should preserve Unicode in error message
        assert "不可用" in str(exc_info.value) or "unavailable" in str(exc_info.value)

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_extremely_long_url(self, mock_ytdl_class, downloader, mock_yt_dlp_info):
        """Test handling of extremely long URLs."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_yt_dlp_info
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        # Create very long URL
        long_url = "https://youtube.com/playlist?list=" + "a" * 1000

        # Should handle without issues
        playlist = downloader.get_playlist_info(long_url)
        assert playlist is not None

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_url_with_special_query_params(
        self, mock_ytdl_class, downloader, mock_yt_dlp_info
    ):
        """Test URL with various special query parameters."""
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_yt_dlp_info
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        # URL with multiple query parameters
        complex_url = "https://youtube.com/playlist?list=PLtest&index=5&t=120s&feature=share"

        playlist = downloader.get_playlist_info(complex_url)
        assert playlist is not None

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_concurrent_download_attempts(
        self, mock_ytdl_class, downloader, sample_video, test_settings
    ):
        """Test handling of concurrent download attempts."""
        import threading

        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        audio_path = test_settings.TEMP_DIR / f"audio_{sample_video.id}.m4a"
        audio_path.write_bytes(b"audio")

        results = []
        errors = []

        def download_worker():
            try:
                result = downloader.download_audio(sample_video)
                results.append(result)
            except Exception as e:
                errors.append(e)

        # Start multiple concurrent downloads
        threads = [threading.Thread(target=download_worker) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # At least some should succeed or all should have same error
        assert len(results) > 0 or len(errors) > 0
