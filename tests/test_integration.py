"""Integration tests for YouTube Transcript AI."""

import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.downloader import VideoDownloader
from app.transcriber import Transcriber
from app.playlist import PlaylistManager
from app.processor import VideoProcessor
from app.models import VideoStatus


@pytest.mark.integration
class TestEndToEndWorkflow:
    """End-to-end integration tests."""

    @pytest.fixture
    def mock_yt_dlp_playlist(self):
        """Mock yt-dlp playlist extraction."""
        return {
            "id": "PLtest123",
            "title": "Integration Test Playlist",
            "entries": [
                {
                    "id": "video1",
                    "title": "Test Video 1",
                    "url": "https://youtube.com/watch?v=video1",
                    "duration": 120,
                },
                {
                    "id": "video2",
                    "title": "Test Video 2",
                    "url": "https://youtube.com/watch?v=video2",
                    "duration": 180,
                },
            ],
        }

    @pytest.fixture
    def mock_transcription(self):
        """Mock transcription result."""
        return {
            "text": "This is a test transcription from integration test.",
            "language": "en",
            "segments": [
                {
                    "start": 0.0,
                    "end": 3.0,
                    "text": "This is a test transcription",
                },
                {
                    "start": 3.0,
                    "end": 6.0,
                    "text": "from integration test.",
                },
            ],
        }

    @patch("app.downloader.yt_dlp.YoutubeDL")
    @patch("app.transcription_backends.get_transcription_backend")
    def test_complete_workflow(
        self,
        mock_get_backend,
        mock_ytdl_class,
        mock_yt_dlp_playlist,
        mock_transcription,
        test_settings,
        temp_dir,
        monkeypatch,
    ):
        """Test complete workflow from playlist URL to transcripts."""
        monkeypatch.setattr("config.settings", test_settings)

        # Mock yt-dlp
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_yt_dlp_playlist
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        # Mock backend
        mock_backend = MagicMock()
        mock_backend.transcribe.return_value = mock_transcription
        mock_get_backend.return_value = mock_backend

        # Create processor
        processor = VideoProcessor()

        # Mock download_audio to create fake audio files
        def mock_download(video, progress_callback=None):
            audio_path = test_settings.TEMP_DIR / f"audio_{video.id}.m4a"
            audio_path.write_bytes(b"fake audio data")
            return audio_path

        processor.downloader.download_audio = mock_download

        # Process playlist (but stop after fetching info)
        with patch("app.processor.Live"), patch("app.processor.Progress"):
            processor.manager.state.current_playlist = processor.downloader.get_playlist_info(
                "https://youtube.com/playlist?list=PLtest123"
            )
            processor.manager.save_state()

        # Verify playlist info
        assert processor.manager.state.current_playlist is not None
        assert processor.manager.state.current_playlist.total_videos == 2
        assert len(processor.manager.state.current_playlist.videos) == 2

        # Process first video
        video1 = processor.manager.state.current_playlist.videos[0]
        audio_path = processor.downloader.download_audio(video1)
        assert audio_path.exists()

        # Transcribe
        transcript_dir = processor.transcriber.transcribe(audio_path, video1)
        assert transcript_dir.exists()

        # Verify outputs
        assert (transcript_dir / "transcript.txt").exists()
        assert (transcript_dir / "transcript.vtt").exists()
        assert (transcript_dir / "metadata.json").exists()

        # Verify text content
        text_content = (transcript_dir / "transcript.txt").read_text()
        assert "integration test" in text_content

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_playlist_info_extraction(
        self, mock_ytdl_class, mock_yt_dlp_playlist, test_settings, monkeypatch
    ):
        """Test playlist information extraction."""
        monkeypatch.setattr("config.settings", test_settings)

        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_yt_dlp_playlist
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        downloader = VideoDownloader()
        playlist = downloader.get_playlist_info("https://youtube.com/playlist?list=PLtest123")

        assert playlist.id == "PLtest123"
        assert playlist.title == "Integration Test Playlist"
        assert playlist.total_videos == 2
        assert playlist.videos[0].id == "video1"
        assert playlist.videos[1].id == "video2"

    @patch("app.downloader.yt_dlp.YoutubeDL")
    def test_audio_download(
        self, mock_ytdl_class, sample_video, test_settings, monkeypatch
    ):
        """Test audio download creates file."""
        monkeypatch.setattr("config.settings", test_settings)

        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        # Simulate download by creating file
        def mock_download_side_effect(urls):
            output_path = test_settings.TEMP_DIR / f"audio_{sample_video.id}.m4a"
            output_path.write_bytes(b"fake audio data")

        mock_ytdl.download.side_effect = mock_download_side_effect

        downloader = VideoDownloader()
        audio_path = downloader.download_audio(sample_video)

        assert audio_path.exists()
        assert audio_path.suffix == ".m4a"

    @patch("app.transcription_backends.get_transcription_backend")
    def test_transcription_creates_outputs(
        self, mock_get_backend, mock_transcription, sample_audio_file, sample_video, test_settings, monkeypatch
    ):
        """Test transcription creates all output files."""
        monkeypatch.setattr("config.settings", test_settings)

        mock_backend = MagicMock()
        mock_backend.transcribe.return_value = mock_transcription
        mock_get_backend.return_value = mock_backend

        transcriber = Transcriber()
        output_dir = transcriber.transcribe(sample_audio_file, sample_video)

        # Verify all outputs exist
        assert (output_dir / "transcript.txt").exists()
        assert (output_dir / "transcript.vtt").exists()
        assert (output_dir / "transcript.srt").exists()
        assert (output_dir / "metadata.json").exists()

    def test_state_persistence(self, sample_app_state, test_settings, monkeypatch):
        """Test state persistence across sessions."""
        monkeypatch.setattr("config.settings", test_settings)

        # Create manager and save state
        manager1 = PlaylistManager()
        manager1.state = sample_app_state
        manager1.save_state()

        # Create new manager and verify state loaded
        manager2 = PlaylistManager()
        assert manager2.state.current_playlist is not None
        assert manager2.state.current_playlist.id == sample_app_state.current_playlist.id
        assert manager2.state.current_video_index == sample_app_state.current_video_index

    def test_resume_workflow(self, sample_app_state, test_settings, monkeypatch):
        """Test resume workflow after interruption."""
        monkeypatch.setattr("config.settings", test_settings)

        # Save initial state
        manager = PlaylistManager()
        manager.state = sample_app_state
        manager.state.current_video_index = 0
        manager.save_state()

        # Simulate processing first video
        manager.mark_video_status(VideoStatus.COMPLETED)
        manager.move_to_next_video()

        # Verify can resume from second video
        assert manager.state.current_video_index == 1
        assert not manager.is_complete()

    def test_error_handling_and_retry(self, sample_app_state, test_settings, monkeypatch):
        """Test error handling and retry logic."""
        monkeypatch.setattr("config.settings", test_settings)

        manager = PlaylistManager()
        manager.state = sample_app_state

        video = manager.get_current_video()
        assert video is not None

        # Mark as failed
        manager.mark_video_failed("Download error")
        assert video.status == VideoStatus.FAILED
        assert video.retry_count == 1

        # Can retry
        assert manager.can_retry(video)

        # Mark as failed again
        manager.mark_video_failed("Download error again")
        assert video.retry_count == 2

        # Can still retry (MAX_RETRIES = 2)
        assert manager.can_retry(video)

        # One more failure
        manager.mark_video_failed("Download error third time")
        assert video.retry_count == 3

        # Cannot retry anymore
        assert not manager.can_retry(video)

    @patch("app.downloader.yt_dlp.YoutubeDL")
    @patch("app.transcription_backends.get_transcription_backend")
    def test_multiple_videos_processing(
        self,
        mock_get_backend,
        mock_ytdl_class,
        mock_yt_dlp_playlist,
        mock_transcription,
        test_settings,
        monkeypatch,
    ):
        """Test processing multiple videos in sequence."""
        monkeypatch.setattr("config.settings", test_settings)

        # Mock yt-dlp
        mock_ytdl = MagicMock()
        mock_ytdl.extract_info.return_value = mock_yt_dlp_playlist
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

        # Mock backend
        mock_backend = MagicMock()
        mock_backend.transcribe.return_value = mock_transcription
        mock_get_backend.return_value = mock_backend

        downloader = VideoDownloader()
        transcriber = Transcriber()
        manager = PlaylistManager()

        # Get playlist
        playlist = downloader.get_playlist_info("https://youtube.com/playlist?list=PLtest123")
        manager.state.current_playlist = playlist
        manager.save_state()

        # Process each video
        processed_count = 0
        while not manager.is_complete():
            video = manager.get_current_video()
            if video is None:
                break

            # Mock download
            audio_path = test_settings.TEMP_DIR / f"audio_{video.id}.m4a"
            audio_path.write_bytes(b"fake audio")

            # Transcribe
            transcript_dir = transcriber.transcribe(audio_path, video)

            # Mark completed
            manager.mark_video_completed(transcript_dir)
            manager.move_to_next_video()

            processed_count += 1

        assert processed_count == 2
        assert manager.is_complete()

        # Verify summary
        summary = manager.get_summary()
        assert summary["total"] == 2
        assert summary["completed"] == 2
        assert summary["failed"] == 0

    def test_output_directory_structure(
        self, sample_video, sample_audio_file, mock_transcription, test_settings, monkeypatch
    ):
        """Test that output directory structure is correct."""
        monkeypatch.setattr("config.settings", test_settings)

        with patch("app.transcription_backends.get_transcription_backend") as mock_get_backend:
            mock_backend = MagicMock()
            mock_backend.transcribe.return_value = mock_transcription
            mock_get_backend.return_value = mock_backend

            transcriber = Transcriber()
            output_dir = transcriber.transcribe(sample_audio_file, sample_video)

            # Verify directory structure
            expected_dir = test_settings.OUTPUT_DIR / sample_video.title
            assert output_dir == expected_dir
            assert output_dir.is_dir()

            # Verify all expected files
            expected_files = ["transcript.txt", "transcript.vtt", "transcript.srt", "metadata.json"]
            for filename in expected_files:
                assert (output_dir / filename).exists()

    def test_metadata_content(
        self, sample_video, sample_audio_file, mock_transcription, test_settings, monkeypatch
    ):
        """Test metadata file content is correct."""
        monkeypatch.setattr("config.settings", test_settings)

        with patch("app.transcription_backends.get_transcription_backend") as mock_get_backend:
            mock_backend = MagicMock()
            mock_backend.transcribe.return_value = mock_transcription
            mock_get_backend.return_value = mock_backend

            transcriber = Transcriber()
            output_dir = transcriber.transcribe(sample_audio_file, sample_video)

            # Read and verify metadata
            metadata_file = output_dir / "metadata.json"
            with open(metadata_file) as f:
                metadata = json.load(f)

            assert metadata["video_id"] == sample_video.id
            assert metadata["video_title"] == sample_video.title
            assert metadata["video_url"] == sample_video.url
            assert metadata["duration"] == sample_video.duration
            assert metadata["language"] == "en"
            assert metadata["segments_count"] == 2

    def test_vtt_format_validity(
        self, sample_video, sample_audio_file, mock_transcription, test_settings, monkeypatch
    ):
        """Test that VTT output has valid format."""
        monkeypatch.setattr("config.settings", test_settings)

        with patch("app.transcription_backends.get_transcription_backend") as mock_get_backend:
            mock_backend = MagicMock()
            mock_backend.transcribe.return_value = mock_transcription
            mock_get_backend.return_value = mock_backend

            transcriber = Transcriber()
            output_dir = transcriber.transcribe(sample_audio_file, sample_video)

            vtt_content = (output_dir / "transcript.vtt").read_text()

            # Verify VTT format
            assert vtt_content.startswith("WEBVTT")
            assert "-->" in vtt_content
            assert "00:00:00.000" in vtt_content

    def test_srt_format_validity(
        self, sample_video, sample_audio_file, mock_transcription, test_settings, monkeypatch
    ):
        """Test that SRT output has valid format."""
        monkeypatch.setattr("config.settings", test_settings)

        with patch("app.transcription_backends.get_transcription_backend") as mock_get_backend:
            mock_backend = MagicMock()
            mock_backend.transcribe.return_value = mock_transcription
            mock_get_backend.return_value = mock_backend

            transcriber = Transcriber()
            output_dir = transcriber.transcribe(sample_audio_file, sample_video)

            srt_content = (output_dir / "transcript.srt").read_text()

            # Verify SRT format
            assert "1\n" in srt_content  # Sequence number
            assert "-->" in srt_content
            assert "00:00:00,000" in srt_content  # SRT uses comma
