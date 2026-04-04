"""Unit tests for transcriber."""

import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch, mock_open

from app.transcriber import Transcriber
from app.models import VideoInfo


class TestTranscriber:
    """Tests for Transcriber class."""

    @pytest.fixture
    def mock_backend(self, mock_transcription_result):
        """Create a mock transcription backend."""
        backend = MagicMock()
        backend.transcribe.return_value = mock_transcription_result
        return backend

    @patch("app.transcription_backends.get_transcription_backend")
    def test_init_with_mlx_backend(self, mock_get_backend, test_settings, monkeypatch):
        """Test initialization with MLX backend."""
        monkeypatch.setattr("config.settings", test_settings)
        mock_backend = MagicMock()
        mock_get_backend.return_value = mock_backend

        transcriber = Transcriber(backend_type="mlx", model_name="test-model")

        assert transcriber.backend_type == "mlx"
        assert transcriber.model_name == "test-model"
        mock_get_backend.assert_called_once_with("mlx", model_name="test-model")

    @patch("app.transcription_backends.get_transcription_backend")
    def test_init_with_openai_backend(self, mock_get_backend, test_settings, monkeypatch):
        """Test initialization with OpenAI backend."""
        monkeypatch.setattr("config.settings", test_settings)
        mock_backend = MagicMock()
        mock_get_backend.return_value = mock_backend

        transcriber = Transcriber(backend_type="openai")

        mock_get_backend.assert_called_once_with(
            "openai",
            model_name=test_settings.WHISPER_MODEL,
            api_key=test_settings.OPENAI_API_KEY,
            model="whisper-1",
        )

    @patch("app.transcription_backends.get_transcription_backend")
    def test_init_with_groq_backend(self, mock_get_backend, test_settings, monkeypatch):
        """Test initialization with Groq backend."""
        monkeypatch.setattr("config.settings", test_settings)
        mock_backend = MagicMock()
        mock_get_backend.return_value = mock_backend

        transcriber = Transcriber(backend_type="groq")

        mock_get_backend.assert_called_once_with(
            "groq",
            model_name=test_settings.WHISPER_MODEL,
            api_key=test_settings.GROQ_API_KEY,
            model="whisper-large-v3-turbo",
        )

    @patch("app.transcription_backends.get_transcription_backend")
    def test_init_with_default_backend(self, mock_get_backend, test_settings, monkeypatch):
        """Test initialization with default backend from settings."""
        monkeypatch.setattr("config.settings", test_settings)
        mock_backend = MagicMock()
        mock_get_backend.return_value = mock_backend

        transcriber = Transcriber()

        assert transcriber.backend_type == test_settings.WHISPER_BACKEND

    @patch("app.transcription_backends.get_transcription_backend")
    def test_init_openai_without_api_key_raises_error(self, mock_get_backend, monkeypatch):
        """Test error when OpenAI backend selected without API key."""
        settings = MagicMock()
        settings.WHISPER_BACKEND = "openai"
        settings.OPENAI_API_KEY = ""
        settings.WHISPER_MODEL = "test-model"
        monkeypatch.setattr("config.settings", settings)

        with pytest.raises(ValueError, match="OPENAI_API_KEY not set"):
            Transcriber(backend_type="openai")

    @patch("app.transcription_backends.get_transcription_backend")
    def test_init_groq_without_api_key_raises_error(self, mock_get_backend, monkeypatch):
        """Test error when Groq backend selected without API key."""
        settings = MagicMock()
        settings.WHISPER_BACKEND = "groq"
        settings.GROQ_API_KEY = ""
        settings.WHISPER_MODEL = "test-model"
        monkeypatch.setattr("config.settings", settings)

        with pytest.raises(ValueError, match="GROQ_API_KEY not set"):
            Transcriber(backend_type="groq")

    @patch("app.transcription_backends.get_transcription_backend")
    def test_transcribe_success(
        self, mock_get_backend, mock_backend, sample_audio_file, sample_video, test_settings, monkeypatch
    ):
        """Test successful transcription."""
        monkeypatch.setattr("config.settings", test_settings)
        mock_get_backend.return_value = mock_backend

        transcriber = Transcriber()
        output_dir = transcriber.transcribe(sample_audio_file, sample_video)

        assert output_dir.exists()
        assert output_dir.is_dir()
        mock_backend.transcribe.assert_called_once()

    @patch("app.transcription_backends.get_transcription_backend")
    def test_transcribe_creates_output_directory(
        self, mock_get_backend, mock_backend, sample_audio_file, sample_video, test_settings, monkeypatch
    ):
        """Test that output directory is created."""
        monkeypatch.setattr("config.settings", test_settings)
        mock_get_backend.return_value = mock_backend

        transcriber = Transcriber()
        output_dir = transcriber.transcribe(sample_audio_file, sample_video)

        expected_dir = test_settings.OUTPUT_DIR / sample_video.title
        assert output_dir == expected_dir
        assert expected_dir.exists()

    @patch("app.transcription_backends.get_transcription_backend")
    def test_transcribe_audio_not_found_raises_error(
        self, mock_get_backend, mock_backend, sample_video, test_settings, temp_dir, monkeypatch
    ):
        """Test error when audio file doesn't exist."""
        monkeypatch.setattr("config.settings", test_settings)
        mock_get_backend.return_value = mock_backend

        non_existent_file = temp_dir / "non_existent.m4a"

        with pytest.raises(FileNotFoundError, match="Audio file not found"):
            transcriber = Transcriber()
            transcriber.transcribe(non_existent_file, sample_video)

    @patch("app.transcription_backends.get_transcription_backend")
    def test_transcribe_saves_text_file(
        self, mock_get_backend, mock_backend, sample_audio_file, sample_video, test_settings, monkeypatch
    ):
        """Test that text transcript is saved."""
        monkeypatch.setattr("config.settings", test_settings)
        test_settings.SAVE_TEXT = True
        mock_get_backend.return_value = mock_backend

        transcriber = Transcriber()
        output_dir = transcriber.transcribe(sample_audio_file, sample_video)

        text_file = output_dir / "transcript.txt"
        assert text_file.exists()
        content = text_file.read_text()
        assert "This is a test transcription" in content

    @patch("app.transcription_backends.get_transcription_backend")
    def test_transcribe_saves_vtt_file(
        self, mock_get_backend, mock_backend, sample_audio_file, sample_video, test_settings, monkeypatch
    ):
        """Test that VTT file is saved."""
        monkeypatch.setattr("config.settings", test_settings)
        test_settings.SAVE_VTT = True
        mock_get_backend.return_value = mock_backend

        transcriber = Transcriber()
        output_dir = transcriber.transcribe(sample_audio_file, sample_video)

        vtt_file = output_dir / "transcript.vtt"
        assert vtt_file.exists()
        content = vtt_file.read_text()
        assert "WEBVTT" in content
        assert "00:00:00.000" in content

    @patch("app.transcription_backends.get_transcription_backend")
    def test_transcribe_saves_srt_file(
        self, mock_get_backend, mock_backend, sample_audio_file, sample_video, test_settings, monkeypatch
    ):
        """Test that SRT file is saved."""
        monkeypatch.setattr("config.settings", test_settings)
        test_settings.SAVE_SRT = True
        mock_get_backend.return_value = mock_backend

        transcriber = Transcriber()
        output_dir = transcriber.transcribe(sample_audio_file, sample_video)

        srt_file = output_dir / "transcript.srt"
        assert srt_file.exists()
        content = srt_file.read_text()
        assert "00:00:00,000" in content

    @patch("app.transcription_backends.get_transcription_backend")
    def test_transcribe_saves_metadata(
        self, mock_get_backend, mock_backend, sample_audio_file, sample_video, test_settings, monkeypatch
    ):
        """Test that metadata file is saved."""
        monkeypatch.setattr("config.settings", test_settings)
        mock_get_backend.return_value = mock_backend

        transcriber = Transcriber()
        output_dir = transcriber.transcribe(sample_audio_file, sample_video)

        metadata_file = output_dir / "metadata.json"
        assert metadata_file.exists()

        with open(metadata_file) as f:
            metadata = json.load(f)

        assert metadata["video_id"] == sample_video.id
        assert metadata["video_title"] == sample_video.title
        assert metadata["video_url"] == sample_video.url
        assert metadata["language"] == "en"

    @patch("app.transcription_backends.get_transcription_backend")
    def test_transcribe_with_progress_callback(
        self, mock_get_backend, mock_backend, sample_audio_file, sample_video, test_settings, mock_progress_callback, monkeypatch
    ):
        """Test transcription with progress callback."""
        monkeypatch.setattr("config.settings", test_settings)
        mock_get_backend.return_value = mock_backend

        transcriber = Transcriber()
        output_dir = transcriber.transcribe(
            sample_audio_file, sample_video, progress_callback=mock_progress_callback
        )

        # Should call progress callback with 100 at completion
        mock_progress_callback.assert_called_with(100)

    @patch("app.transcription_backends.get_transcription_backend")
    def test_transcribe_respects_save_settings(
        self, mock_get_backend, mock_backend, sample_audio_file, sample_video, test_settings, monkeypatch
    ):
        """Test that save settings are respected."""
        monkeypatch.setattr("config.settings", test_settings)
        test_settings.SAVE_TEXT = True
        test_settings.SAVE_VTT = False
        test_settings.SAVE_SRT = False
        mock_get_backend.return_value = mock_backend

        transcriber = Transcriber()
        output_dir = transcriber.transcribe(sample_audio_file, sample_video)

        assert (output_dir / "transcript.txt").exists()
        assert not (output_dir / "transcript.vtt").exists()
        assert not (output_dir / "transcript.srt").exists()

    def test_format_timestamp_vtt(self):
        """Test VTT timestamp formatting."""
        timestamp = Transcriber._format_timestamp_vtt(125.5)
        assert timestamp == "00:02:05.500"

        timestamp = Transcriber._format_timestamp_vtt(3661.123)
        assert timestamp == "01:01:01.123"

    def test_format_timestamp_srt(self):
        """Test SRT timestamp formatting."""
        timestamp = Transcriber._format_timestamp_srt(125.5)
        assert timestamp == "00:02:05,500"

        timestamp = Transcriber._format_timestamp_srt(3661.123)
        assert timestamp == "01:01:01,123"

    @patch("app.transcription_backends.get_transcription_backend")
    def test_transcribe_backend_error_propagates(
        self, mock_get_backend, sample_audio_file, sample_video, test_settings, monkeypatch
    ):
        """Test that backend errors are propagated."""
        monkeypatch.setattr("config.settings", test_settings)
        mock_backend = MagicMock()
        mock_backend.transcribe.side_effect = Exception("Backend error")
        mock_get_backend.return_value = mock_backend

        transcriber = Transcriber()

        with pytest.raises(Exception, match="Backend error"):
            transcriber.transcribe(sample_audio_file, sample_video)
