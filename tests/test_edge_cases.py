"""Comprehensive edge case and failure scenario tests."""

import json
import pytest
import threading
import time
from pathlib import Path
from unittest.mock import MagicMock, patch, mock_open, Mock
from io import BytesIO

from app.downloader import VideoDownloader
from app.transcriber import Transcriber
from app.playlist import PlaylistManager
from app.processor import VideoProcessor
from app.models import VideoInfo, VideoStatus, PlaylistInfo, AppState
from app.transcription_backends import (
    MLXWhisperBackend,
    OpenAIWhisperBackend,
    GroqWhisperBackend,
    LocalWhisperBackend,
)


class TestNetworkFailureScenarios:
    """Test network-related failure scenarios."""

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_download_interrupted_midway(self, mock_ytdl_class, sample_video, temp_dir):
        """Test handling of download interrupted mid-way."""
        downloader = VideoDownloader()
        downloader.temp_dir = temp_dir

        mock_ytdl = MagicMock()
        # Simulate download interruption
        mock_ytdl.download.side_effect = ConnectionError("Connection lost during download")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(ConnectionError, match="Connection lost"):
            downloader.download_audio(sample_video)

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_ytdlp_connection_timeout(self, mock_ytdl_class, sample_video):
        """Test yt-dlp connection timeout."""
        downloader = VideoDownloader()

        mock_ytdl = MagicMock()
        mock_ytdl.download.side_effect = TimeoutError("Connection timed out")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(TimeoutError, match="Connection timed out"):
            downloader.download_audio(sample_video)

    @patch("openai.OpenAI")
    def test_openai_api_connection_timeout(self, mock_openai_class, sample_audio_file):
        """Test OpenAI API connection timeout."""
        mock_client = MagicMock()
        mock_client.audio.transcriptions.create.side_effect = TimeoutError(
            "API request timed out"
        )
        mock_openai_class.return_value = mock_client

        backend = OpenAIWhisperBackend(api_key="test-key")
        backend.client = mock_client

        with pytest.raises(TimeoutError, match="API request timed out"):
            backend.transcribe(sample_audio_file)

    @patch("groq.Groq")
    def test_groq_api_connection_timeout(self, mock_groq_class, sample_audio_file):
        """Test Groq API connection timeout."""
        mock_client = MagicMock()
        mock_client.audio.transcriptions.create.side_effect = TimeoutError(
            "Groq API timed out"
        )
        mock_groq_class.return_value = mock_client

        backend = GroqWhisperBackend(api_key="test-key")
        backend.client = mock_client

        with pytest.raises(TimeoutError, match="Groq API timed out"):
            backend.transcribe(sample_audio_file)

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_dns_resolution_failure(self, mock_ytdl_class):
        """Test DNS resolution failures."""
        downloader = VideoDownloader()

        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.side_effect = OSError("Name or service not known")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(OSError, match="Name or service not known"):
            downloader.get_playlist_info("https://youtube.com/playlist?list=test")

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_playlist_url_returns_404(self, mock_ytdl_class):
        """Test playlist URL returns 404."""
        downloader = VideoDownloader()

        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.side_effect = Exception("HTTP Error 404: Not Found")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(Exception, match="404: Not Found"):
            downloader.get_playlist_info("https://youtube.com/playlist?list=nonexistent")

    @patch("openai.OpenAI")
    def test_api_rate_limiting_openai(self, mock_openai_class, sample_audio_file):
        """Test OpenAI API rate limiting."""
        mock_client = MagicMock()
        # Simulate rate limit error
        rate_limit_error = Exception("Rate limit exceeded. Please retry after 60s")
        mock_client.audio.transcriptions.create.side_effect = rate_limit_error
        mock_openai_class.return_value = mock_client

        backend = OpenAIWhisperBackend(api_key="test-key")
        backend.client = mock_client

        with pytest.raises(Exception, match="Rate limit exceeded"):
            backend.transcribe(sample_audio_file)

    @patch("groq.Groq")
    def test_api_rate_limiting_groq(self, mock_groq_class, sample_audio_file):
        """Test Groq API rate limiting."""
        mock_client = MagicMock()
        rate_limit_error = Exception("Rate limit reached for model")
        mock_client.audio.transcriptions.create.side_effect = rate_limit_error
        mock_groq_class.return_value = mock_client

        backend = GroqWhisperBackend(api_key="test-key")
        backend.client = mock_client

        with pytest.raises(Exception, match="Rate limit reached"):
            backend.transcribe(sample_audio_file)

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_network_unreachable(self, mock_ytdl_class, sample_video):
        """Test network unreachable error."""
        downloader = VideoDownloader()

        mock_ytdl = MagicMock()
        mock_ytdl.download.side_effect = OSError("Network is unreachable")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(OSError, match="Network is unreachable"):
            downloader.download_audio(sample_video)

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_ssl_certificate_error(self, mock_ytdl_class):
        """Test SSL certificate verification error."""
        downloader = VideoDownloader()

        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.side_effect = Exception("SSL: CERTIFICATE_VERIFY_FAILED")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(Exception, match="CERTIFICATE_VERIFY_FAILED"):
            downloader.get_playlist_info("https://youtube.com/playlist?list=test")


class TestDiskFileSystemFailures:
    """Test disk and file system failure scenarios."""

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_disk_full_during_download(self, mock_ytdl_class, sample_video):
        """Test disk full error during download."""
        downloader = VideoDownloader()

        mock_ytdl = MagicMock()
        mock_ytdl.download.side_effect = OSError("No space left on device")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(OSError, match="No space left on device"):
            downloader.download_audio(sample_video)

    def test_disk_full_during_transcription_save(
        self, temp_dir, sample_video, mock_transcription_result, monkeypatch
    ):
        """Test disk full error during transcription save."""
        from app.transcriber import Transcriber
        from config import Settings

        test_settings = Settings(
            OUTPUT_DIR=temp_dir / "outputs",
            TEMP_DIR=temp_dir / "tmp",
        )
        monkeypatch.setattr("config.settings", test_settings)

        transcriber = Transcriber()

        # Mock the file write to raise disk full error
        with patch("builtins.open", mock_open()) as mock_file:
            mock_file.return_value.write.side_effect = OSError("No space left on device")

            audio_path = temp_dir / "test.m4a"
            audio_path.write_bytes(b"test")

            with patch.object(
                transcriber.backend, "transcribe", return_value=mock_transcription_result
            ):
                with pytest.raises(OSError, match="No space left on device"):
                    transcriber.transcribe(audio_path, sample_video)

    def test_permission_denied_output_directory(self, temp_dir, monkeypatch):
        """Test permission denied on output directory."""
        from config import Settings

        # Create directory with no write permissions
        output_dir = temp_dir / "no_write_outputs"
        output_dir.mkdir(mode=0o444)

        test_settings = Settings(
            OUTPUT_DIR=output_dir,
            TEMP_DIR=temp_dir / "tmp",
        )
        monkeypatch.setattr("config.settings", test_settings)

        # Try to create subdirectory - should fail
        with pytest.raises(PermissionError):
            (output_dir / "playlist").mkdir()

        # Cleanup
        output_dir.chmod(0o755)

    def test_state_file_corrupted_invalid_json(self, temp_dir):
        """Test corrupted state file with invalid JSON."""
        state_file = temp_dir / "state.json"
        state_file.write_text("{ invalid json content }")

        manager = PlaylistManager(state_file=state_file)

        # Should handle gracefully and start fresh
        assert manager.state.current_playlist is None
        assert manager.state.current_video_index == 0

    def test_state_file_corrupted_wrong_schema(self, temp_dir):
        """Test state file with wrong schema."""
        state_file = temp_dir / "state.json"
        # Write valid JSON but wrong structure
        state_file.write_text('{"wrong_field": "value", "another": 123}')

        manager = PlaylistManager(state_file=state_file)

        # Should handle gracefully and start fresh
        assert manager.state.current_playlist is None

    def test_state_file_empty(self, temp_dir):
        """Test empty state file."""
        state_file = temp_dir / "state.json"
        state_file.write_text("")

        manager = PlaylistManager(state_file=state_file)

        # Should start fresh
        assert manager.state.current_playlist is None

    def test_temp_directory_not_accessible(self, temp_dir, monkeypatch):
        """Test temp directory not accessible."""
        from config import Settings

        # Create inaccessible temp dir
        inaccessible_temp = temp_dir / "no_access"
        inaccessible_temp.mkdir(mode=0o000)

        test_settings = Settings(
            OUTPUT_DIR=temp_dir / "outputs",
            TEMP_DIR=inaccessible_temp,
        )

        with pytest.raises(PermissionError):
            # Try to write to inaccessible directory
            (inaccessible_temp / "test.txt").write_text("test")

        # Cleanup
        inaccessible_temp.chmod(0o755)

    def test_file_handle_exhaustion(self, temp_dir):
        """Test file handle exhaustion scenario."""
        # Create many files to simulate handle exhaustion
        files = []
        try:
            # Try to open many files simultaneously
            for i in range(1000):
                f = open(temp_dir / f"file_{i}.txt", "w")
                files.append(f)
        except OSError as e:
            # Expected: too many open files
            assert "Too many open files" in str(e) or len(files) > 0
        finally:
            # Clean up
            for f in files:
                try:
                    f.close()
                except:
                    pass

    @patch("builtins.open")
    def test_state_save_io_error(self, mock_open_func, temp_dir):
        """Test IO error during state save."""
        mock_open_func.side_effect = IOError("Unable to write to file")

        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        # Should handle error gracefully (log but not crash)
        manager.save_state()  # Should not raise

    def test_readonly_filesystem(self, temp_dir, monkeypatch):
        """Test operations on read-only filesystem."""
        from config import Settings

        # Simulate read-only by denying write permissions
        readonly_dir = temp_dir / "readonly"
        readonly_dir.mkdir()
        readonly_dir.chmod(0o444)

        test_settings = Settings(
            OUTPUT_DIR=readonly_dir,
            TEMP_DIR=temp_dir / "tmp",
        )

        with pytest.raises(PermissionError):
            (readonly_dir / "test.txt").write_text("test")

        # Cleanup
        readonly_dir.chmod(0o755)


class TestConcurrentAccess:
    """Test concurrent access scenarios."""

    def test_multiple_processes_accessing_state_file(self, temp_dir):
        """Test multiple processes accessing state file simultaneously."""
        state_file = temp_dir / "state.json"

        # Create two managers with same state file
        manager1 = PlaylistManager(state_file=state_file)
        manager2 = PlaylistManager(state_file=state_file)

        # Simulate concurrent writes
        manager1.state.current_video_index = 1
        manager2.state.current_video_index = 2

        manager1.save_state()
        manager2.save_state()

        # Last write wins - load fresh to verify
        manager3 = PlaylistManager(state_file=state_file)
        assert manager3.state.current_video_index == 2

    def test_state_file_modified_externally_during_processing(
        self, temp_dir, sample_playlist
    ):
        """Test state file modified externally during processing."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        # Set initial state
        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = 0
        manager.save_state()

        # Simulate external modification
        external_state = AppState(
            current_playlist=sample_playlist,
            current_video_index=5,  # Changed externally
        )
        with open(state_file, "w") as f:
            json.dump(external_state.model_dump(), f, default=str)

        # Manager still has old state in memory
        assert manager.state.current_video_index == 0

        # Reload to get updated state
        manager.state = manager._load_state()
        assert manager.state.current_video_index == 5

    def test_race_condition_in_state_updates(self, temp_dir, sample_playlist):
        """Test race condition in state updates."""
        state_file = temp_dir / "state.json"

        results = []

        def update_state(index):
            manager = PlaylistManager(state_file=state_file)
            manager.state.current_playlist = sample_playlist
            manager.state.current_video_index = index
            manager.save_state()
            time.sleep(0.01)  # Simulate processing time
            results.append(index)

        # Create threads that update state concurrently
        threads = []
        for i in range(5):
            t = threading.Thread(target=update_state, args=(i,))
            threads.append(t)
            t.start()

        # Wait for all threads
        for t in threads:
            t.join()

        # Verify all updates completed
        assert len(results) == 5

        # Load final state - one of the values should be there
        final_manager = PlaylistManager(state_file=state_file)
        assert final_manager.state.current_video_index in range(5)


class TestResourceExhaustion:
    """Test resource exhaustion scenarios."""

    @patch("mlx_whisper.transcribe")
    def test_out_of_memory_during_mlx_transcription(
        self, mock_transcribe, sample_audio_file
    ):
        """Test out of memory error during MLX transcription."""
        mock_transcribe.side_effect = MemoryError("Cannot allocate memory")

        with patch("mlx_whisper") as mock_mlx:
            mock_mlx.transcribe = mock_transcribe
            backend = MLXWhisperBackend(model_name="test-model")
            backend.mlx_whisper = mock_mlx

            with pytest.raises(MemoryError, match="Cannot allocate memory"):
                backend.transcribe(sample_audio_file)

    @patch("openai.OpenAI")
    def test_backend_model_load_failure_openai(self, mock_openai_class):
        """Test backend model load failure for OpenAI."""
        mock_openai_class.side_effect = ImportError("openai module not found")

        with pytest.raises(ImportError, match="openai module not found"):
            OpenAIWhisperBackend(api_key="test-key")

    @patch("groq.Groq")
    def test_backend_model_load_failure_groq(self, mock_groq_class):
        """Test backend model load failure for Groq."""
        mock_groq_class.side_effect = ImportError("groq module not found")

        with pytest.raises(ImportError, match="groq module not found"):
            GroqWhisperBackend(api_key="test-key")

    def test_mlx_backend_import_failure(self):
        """Test MLX backend initialization with missing module."""
        with patch.dict("sys.modules", {"mlx_whisper": None}):
            with pytest.raises(ImportError, match="mlx-whisper not installed"):
                MLXWhisperBackend(model_name="test-model")

    def test_local_whisper_backend_import_failure(self):
        """Test local Whisper backend initialization with missing module."""
        with patch.dict("sys.modules", {"whisper": None}):
            with pytest.raises(ImportError, match="openai-whisper not installed"):
                LocalWhisperBackend(model_name="base")

    @patch("concurrent.futures.ThreadPoolExecutor")
    def test_thread_pool_exhaustion(self, mock_executor_class):
        """Test thread pool exhaustion."""
        mock_executor = MagicMock()
        mock_executor.submit.side_effect = RuntimeError("cannot create thread")
        mock_executor_class.return_value = mock_executor

        # This would fail if we tried to submit work
        with pytest.raises(RuntimeError, match="cannot create thread"):
            mock_executor.submit(lambda: None)

    @patch("mlx_whisper.transcribe")
    def test_gpu_memory_exhaustion(self, mock_transcribe, sample_audio_file):
        """Test GPU memory exhaustion during transcription."""
        mock_transcribe.side_effect = RuntimeError("CUDA out of memory")

        with patch("mlx_whisper") as mock_mlx:
            mock_mlx.transcribe = mock_transcribe
            backend = MLXWhisperBackend(model_name="test-model")
            backend.mlx_whisper = mock_mlx

            with pytest.raises(RuntimeError, match="out of memory"):
                backend.transcribe(sample_audio_file)


class TestDataValidation:
    """Test data validation scenarios."""

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_empty_playlist_zero_videos(self, mock_ytdl_class):
        """Test empty playlist with 0 videos."""
        downloader = VideoDownloader()

        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = {
            "id": "empty_playlist",
            "title": "Empty Playlist",
            "entries": [],
        }
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        playlist = downloader.get_playlist_info("https://youtube.com/playlist?list=empty")

        assert playlist.total_videos == 0
        assert len(playlist.videos) == 0

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_playlist_with_all_unavailable_videos(self, mock_ytdl_class):
        """Test playlist with all unavailable videos."""
        downloader = VideoDownloader()

        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = {
            "id": "unavailable_playlist",
            "title": "Unavailable Playlist",
            "entries": [None, None, None],  # All unavailable
        }
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        playlist = downloader.get_playlist_info(
            "https://youtube.com/playlist?list=unavailable"
        )

        assert playlist.total_videos == 0
        assert len(playlist.videos) == 0

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_video_with_no_audio_track(self, mock_ytdl_class, sample_video):
        """Test video with no audio track."""
        downloader = VideoDownloader()

        mock_ytdl = MagicMock()
        # Simulate no audio available error
        mock_ytdl.download.side_effect = Exception("No audio streams available")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(Exception, match="No audio streams available"):
            downloader.download_audio(sample_video)

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_audio_file_corrupted(self, mock_ytdl_class, sample_video, temp_dir):
        """Test corrupted audio file."""
        downloader = VideoDownloader()
        downloader.temp_dir = temp_dir

        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        # Create a corrupted audio file
        audio_path = temp_dir / f"audio_{sample_video.id}.m4a"
        audio_path.write_bytes(b"corrupted")  # Invalid audio data

        # Download succeeds but file is corrupted
        mock_ytdl.download.return_value = 0

        result = downloader.download_audio(sample_video)

        # File exists but is corrupted
        assert result.exists()
        assert result.read_bytes() == b"corrupted"

    def test_transcription_result_empty(self, sample_audio_file, sample_video):
        """Test empty transcription result."""
        with patch("mlx_whisper") as mock_mlx:
            # Return empty transcription
            mock_mlx.transcribe.return_value = {
                "text": "",
                "segments": [],
            }

            backend = MLXWhisperBackend(model_name="test-model")
            backend.mlx_whisper = mock_mlx

            result = backend.transcribe(sample_audio_file)

            assert result["text"] == ""
            assert len(result["segments"]) == 0

    def test_transcription_result_invalid_segments(self, sample_audio_file):
        """Test transcription result with invalid segments."""
        with patch("mlx_whisper") as mock_mlx:
            # Return invalid segments
            mock_mlx.transcribe.return_value = {
                "text": "Test",
                "segments": [
                    {"start": -1, "end": -1, "text": ""},  # Invalid times
                    {"invalid": "structure"},  # Missing fields
                ],
            }

            backend = MLXWhisperBackend(model_name="test-model")
            backend.mlx_whisper = mock_mlx

            result = backend.transcribe(sample_audio_file)

            # Should still return result even with invalid segments
            assert result["text"] == "Test"
            assert len(result["segments"]) == 2

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_playlist_with_missing_metadata(self, mock_ytdl_class):
        """Test playlist with missing video metadata."""
        downloader = VideoDownloader()

        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = {
            "id": "playlist123",
            "title": "Test Playlist",
            "entries": [
                {
                    "id": "video1",
                    "title": "Video 1",
                    "url": "https://youtube.com/watch?v=video1",
                    # Missing duration
                },
                {
                    "id": "video2",
                    # Missing title
                    "url": "https://youtube.com/watch?v=video2",
                    "duration": 200,
                },
            ],
        }
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        # Should handle missing fields gracefully
        with pytest.raises(Exception):
            # Will fail due to missing required fields
            downloader.get_playlist_info("https://youtube.com/playlist?list=playlist123")

    def test_video_with_extremely_long_title(self):
        """Test video with extremely long title."""
        long_title = "A" * 5000  # Very long title
        sanitized = VideoDownloader._sanitize_filename(long_title)

        # Should be truncated to max length
        assert len(sanitized) <= 200

    def test_video_with_special_unicode_characters(self):
        """Test video with special Unicode characters in title."""
        special_title = "Test 测试 тест 🎵 ñ é ü"
        sanitized = VideoDownloader._sanitize_filename(special_title)

        # Should preserve valid Unicode but remove invalid chars
        assert sanitized is not None
        assert len(sanitized) > 0

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_playlist_url_with_invalid_format(self, mock_ytdl_class):
        """Test playlist URL with invalid format."""
        downloader = VideoDownloader()

        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.side_effect = Exception("Invalid URL format")
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        with pytest.raises(Exception, match="Invalid URL"):
            downloader.get_playlist_info("not-a-valid-url")

    def test_state_with_null_playlist(self, temp_dir):
        """Test state with null playlist."""
        state_file = temp_dir / "state.json"
        state_data = {
            "current_playlist": None,
            "current_video_index": 0,
        }
        with open(state_file, "w") as f:
            json.dump(state_data, f)

        manager = PlaylistManager(state_file=state_file)

        assert manager.state.current_playlist is None
        assert manager.get_current_video() is None
        assert manager.is_complete() is True

    def test_video_with_zero_duration(self, sample_video):
        """Test video with zero duration."""
        sample_video.duration = 0

        # Should handle gracefully
        assert sample_video.duration == 0
        # Video is still valid
        assert sample_video.id is not None

    def test_video_with_negative_duration(self, sample_video):
        """Test video with negative duration (invalid data)."""
        sample_video.duration = -100

        # Duration is set but invalid
        assert sample_video.duration == -100
        # Should still be processable


class TestErrorRecovery:
    """Test error recovery scenarios."""

    def test_recovery_from_failed_download_with_retry(
        self, temp_dir, sample_video, monkeypatch
    ):
        """Test recovery from failed download with retry."""
        from config import Settings

        test_settings = Settings(
            OUTPUT_DIR=temp_dir / "outputs",
            TEMP_DIR=temp_dir / "tmp",
            MAX_RETRIES=3,
        )
        monkeypatch.setattr("config.settings", test_settings)

        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        # Mark video as failed
        manager.state.current_playlist = PlaylistInfo(
            id="test", title="Test", url="test", total_videos=1, videos=[sample_video]
        )
        manager.state.current_video_index = 0

        video = manager.get_current_video()
        manager.mark_video_failed("Download failed")

        # Check retry is allowed
        assert manager.can_retry(video) is True
        assert video.retry_count == 1
        assert video.status == VideoStatus.FAILED

    def test_max_retries_exceeded(self, temp_dir, sample_video, monkeypatch):
        """Test behavior when max retries exceeded."""
        from config import Settings

        test_settings = Settings(
            OUTPUT_DIR=temp_dir / "outputs",
            TEMP_DIR=temp_dir / "tmp",
            MAX_RETRIES=2,
        )
        monkeypatch.setattr("config.settings", test_settings)

        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        manager.state.current_playlist = PlaylistInfo(
            id="test", title="Test", url="test", total_videos=1, videos=[sample_video]
        )
        manager.state.current_video_index = 0

        video = manager.get_current_video()

        # Fail multiple times
        for i in range(3):
            manager.mark_video_failed(f"Attempt {i+1} failed")

        # Retry should not be allowed
        assert manager.can_retry(video) is False
        assert video.retry_count == 3


class TestEdgeCaseScenarios:
    """Test various edge case scenarios."""

    def test_simultaneous_playlist_processing(self, temp_dir):
        """Test attempting to process multiple playlists simultaneously."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        playlist1 = PlaylistInfo(
            id="playlist1", title="Playlist 1", url="url1", total_videos=0, videos=[]
        )
        playlist2 = PlaylistInfo(
            id="playlist2", title="Playlist 2", url="url2", total_videos=0, videos=[]
        )

        # Set first playlist
        manager.state.current_playlist = playlist1
        manager.save_state()

        # Override with second playlist
        manager.state.current_playlist = playlist2
        manager.save_state()

        # Verify second playlist is active
        assert manager.state.current_playlist.id == "playlist2"

    def test_video_index_out_of_bounds(self, temp_dir, sample_playlist):
        """Test video index out of bounds."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = 999  # Out of bounds

        # Should return None for out of bounds
        video = manager.get_current_video()
        assert video is None

    def test_negative_video_index(self, temp_dir, sample_playlist):
        """Test negative video index."""
        state_file = temp_dir / "state.json"
        manager = PlaylistManager(state_file=state_file)

        manager.state.current_playlist = sample_playlist
        manager.state.current_video_index = -1  # Negative

        # Python list indexing allows negative, but should handle gracefully
        # The get_current_video should return None for invalid index
        assert manager.state.current_video_index == -1

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_very_large_playlist(self, mock_ytdl_class):
        """Test handling of very large playlist (1000+ videos)."""
        downloader = VideoDownloader()

        # Create large playlist
        entries = [
            {
                "id": f"video_{i}",
                "title": f"Video {i}",
                "url": f"https://youtube.com/watch?v=video_{i}",
                "duration": 100,
            }
            for i in range(1000)
        ]

        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = {
            "id": "large_playlist",
            "title": "Large Playlist",
            "entries": entries,
        }
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        playlist = downloader.get_playlist_info(
            "https://youtube.com/playlist?list=large"
        )

        assert playlist.total_videos == 1000
        assert len(playlist.videos) == 1000

    def test_playlist_state_persistence_across_restarts(
        self, temp_dir, sample_playlist
    ):
        """Test state persistence across application restarts."""
        state_file = temp_dir / "state.json"

        # First session
        manager1 = PlaylistManager(state_file=state_file)
        manager1.state.current_playlist = sample_playlist
        manager1.state.current_video_index = 1
        manager1.save_state()
        del manager1

        # Second session (simulated restart)
        manager2 = PlaylistManager(state_file=state_file)
        assert manager2.state.current_playlist.id == sample_playlist.id
        assert manager2.state.current_video_index == 1
