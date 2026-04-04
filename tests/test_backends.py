"""Unit tests for transcription backends."""

import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch, ANY

from app.transcription_backends import (
    TranscriptionBackend,
    MLXWhisperBackend,
    OpenAIWhisperBackend,
    GroqWhisperBackend,
    LocalWhisperBackend,
    get_transcription_backend,
)


class TestGetTranscriptionBackend:
    """Tests for backend factory function."""

    def test_get_mlx_backend(self):
        """Test getting MLX backend."""
        with patch("app.transcription_backends.MLXWhisperBackend.__init__", return_value=None):
            backend = get_transcription_backend("mlx", model_name="test-model")
            assert isinstance(backend, MLXWhisperBackend)

    def test_get_openai_backend(self):
        """Test getting OpenAI backend."""
        with patch("app.transcription_backends.OpenAIWhisperBackend.__init__", return_value=None):
            backend = get_transcription_backend(
                "openai", api_key="test-key", model="whisper-1"
            )
            assert isinstance(backend, OpenAIWhisperBackend)

    def test_get_groq_backend(self):
        """Test getting Groq backend."""
        with patch("app.transcription_backends.GroqWhisperBackend.__init__", return_value=None):
            backend = get_transcription_backend(
                "groq", api_key="test-key", model="whisper-large-v3-turbo"
            )
            assert isinstance(backend, GroqWhisperBackend)

    def test_get_local_backend(self):
        """Test getting local backend."""
        with patch("app.transcription_backends.LocalWhisperBackend.__init__", return_value=None):
            backend = get_transcription_backend("local", model_name="base")
            assert isinstance(backend, LocalWhisperBackend)

    def test_get_unknown_backend_raises_error(self):
        """Test error for unknown backend."""
        with pytest.raises(ValueError, match="Unknown backend"):
            get_transcription_backend("unknown_backend")

    def test_get_backend_with_default_model(self):
        """Test backend with default model for local."""
        with patch("app.transcription_backends.LocalWhisperBackend") as mock_class:
            get_transcription_backend("local")
            mock_class.assert_called_once_with(model_name="large-v3-turbo")


class TestMLXWhisperBackend:
    """Tests for MLX Whisper backend."""

    @patch("app.transcription_backends.mlx_whisper")
    def test_init_success(self, mock_mlx):
        """Test successful initialization."""
        backend = MLXWhisperBackend(model_name="test-model")
        assert backend.model_name == "test-model"
        assert backend.mlx_whisper == mock_mlx

    def test_init_import_error(self):
        """Test error when mlx-whisper not installed."""
        with patch("app.transcription_backends.mlx_whisper", side_effect=ImportError):
            # Need to patch the import at module level
            with pytest.raises(ImportError, match="mlx-whisper not installed"):
                # Re-import to trigger the ImportError
                import sys
                if "app.transcription_backends" in sys.modules:
                    del sys.modules["app.transcription_backends"]
                from app.transcription_backends import MLXWhisperBackend
                MLXWhisperBackend(model_name="test")

    @patch("app.transcription_backends.mlx_whisper")
    def test_transcribe_success(self, mock_mlx, sample_audio_file, mock_transcription_result):
        """Test successful transcription."""
        mock_mlx.transcribe.return_value = mock_transcription_result
        backend = MLXWhisperBackend(model_name="test-model")

        result = backend.transcribe(sample_audio_file, language="en")

        assert result["text"] == mock_transcription_result["text"]
        assert result["language"] == "en"
        assert len(result["segments"]) == 2
        mock_mlx.transcribe.assert_called_once_with(
            str(sample_audio_file),
            path_or_hf_repo="test-model",
            language="en",
            word_timestamps=True,
        )

    @patch("app.transcription_backends.mlx_whisper")
    def test_transcribe_with_progress_callback(self, mock_mlx, sample_audio_file, mock_transcription_result, mock_progress_callback):
        """Test transcription with progress callback."""
        mock_mlx.transcribe.return_value = mock_transcription_result
        backend = MLXWhisperBackend(model_name="test-model")

        result = backend.transcribe(
            sample_audio_file, language="en", progress_callback=mock_progress_callback
        )

        # Progress callback should have been called
        assert mock_progress_callback.call_count > 0

    @patch("app.transcription_backends.mlx_whisper")
    def test_transcribe_without_language(self, mock_mlx, sample_audio_file, mock_transcription_result):
        """Test transcription without language (auto-detect)."""
        mock_mlx.transcribe.return_value = mock_transcription_result
        backend = MLXWhisperBackend(model_name="test-model")

        result = backend.transcribe(sample_audio_file)

        mock_mlx.transcribe.assert_called_once_with(
            str(sample_audio_file),
            path_or_hf_repo="test-model",
            language=None,
            word_timestamps=True,
        )


class TestOpenAIWhisperBackend:
    """Tests for OpenAI Whisper backend."""

    @patch("app.transcription_backends.openai")
    def test_init_success(self, mock_openai):
        """Test successful initialization."""
        backend = OpenAIWhisperBackend(api_key="test-key", model="whisper-1")
        assert backend.model == "whisper-1"
        mock_openai.OpenAI.assert_called_once_with(api_key="test-key")

    def test_init_import_error(self):
        """Test error when openai not installed."""
        with patch.dict("sys.modules", {"openai": None}):
            with pytest.raises(ImportError, match="openai not installed"):
                OpenAIWhisperBackend(api_key="test-key")

    @patch("app.transcription_backends.openai")
    def test_transcribe_success(self, mock_openai, sample_audio_file, mock_openai_client):
        """Test successful transcription."""
        mock_openai.OpenAI.return_value = mock_openai_client
        backend = OpenAIWhisperBackend(api_key="test-key", model="whisper-1")

        result = backend.transcribe(sample_audio_file, language="en")

        assert result["text"] == "Test transcription"
        assert result["language"] == "en"
        assert len(result["segments"]) == 1

    @patch("app.transcription_backends.openai")
    def test_transcribe_with_progress_callback(
        self, mock_openai, sample_audio_file, mock_openai_client, mock_progress_callback
    ):
        """Test transcription with progress updates."""
        mock_openai.OpenAI.return_value = mock_openai_client
        backend = OpenAIWhisperBackend(api_key="test-key")

        result = backend.transcribe(
            sample_audio_file, language="en", progress_callback=mock_progress_callback
        )

        # Should call progress callback at different stages
        assert mock_progress_callback.call_count >= 3
        calls = [call[0][0] for call in mock_progress_callback.call_args_list]
        assert 10 in calls
        assert 30 in calls
        assert 90 in calls

    @patch("app.transcription_backends.openai")
    def test_transcribe_without_segments(self, mock_openai, sample_audio_file):
        """Test transcription when response has no segments."""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.text = "Test text"
        mock_response.language = "en"
        # No segments attribute
        del mock_response.segments
        mock_client.audio.transcriptions.create.return_value = mock_response
        mock_openai.OpenAI.return_value = mock_client

        backend = OpenAIWhisperBackend(api_key="test-key")
        result = backend.transcribe(sample_audio_file)

        assert result["text"] == "Test text"
        assert result["segments"] == []


class TestGroqWhisperBackend:
    """Tests for Groq Whisper backend."""

    @patch("app.transcription_backends.groq")
    def test_init_success(self, mock_groq):
        """Test successful initialization."""
        backend = GroqWhisperBackend(api_key="test-key", model="whisper-large-v3-turbo")
        assert backend.model == "whisper-large-v3-turbo"
        mock_groq.Groq.assert_called_once_with(api_key="test-key")

    def test_init_import_error(self):
        """Test error when groq not installed."""
        with patch.dict("sys.modules", {"groq": None}):
            with pytest.raises(ImportError, match="groq not installed"):
                GroqWhisperBackend(api_key="test-key")

    @patch("app.transcription_backends.groq")
    def test_transcribe_success(self, mock_groq, sample_audio_file, mock_groq_client):
        """Test successful transcription."""
        mock_groq.Groq.return_value = mock_groq_client
        backend = GroqWhisperBackend(api_key="test-key")

        result = backend.transcribe(sample_audio_file, language="en")

        assert result["text"] == "Test transcription"
        assert result["language"] == "en"

    @patch("app.transcription_backends.groq")
    def test_transcribe_with_progress_callback(
        self, mock_groq, sample_audio_file, mock_groq_client, mock_progress_callback
    ):
        """Test transcription with progress updates."""
        mock_groq.Groq.return_value = mock_groq_client
        backend = GroqWhisperBackend(api_key="test-key")

        result = backend.transcribe(
            sample_audio_file, language="en", progress_callback=mock_progress_callback
        )

        # Should call progress callback at different stages
        assert mock_progress_callback.call_count >= 3

    @patch("app.transcription_backends.groq")
    def test_transcribe_without_language_attribute(self, mock_groq, sample_audio_file):
        """Test transcription when response has no language attribute."""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.text = "Test text"
        # No language attribute
        del mock_response.language
        mock_response.segments = []
        mock_client.audio.transcriptions.create.return_value = mock_response
        mock_groq.Groq.return_value = mock_client

        backend = GroqWhisperBackend(api_key="test-key")
        result = backend.transcribe(sample_audio_file, language="fr")

        # Should default to provided language or "en"
        assert result["language"] == "fr"


class TestLocalWhisperBackend:
    """Tests for local Whisper backend."""

    @patch("app.transcription_backends.whisper")
    def test_init_success(self, mock_whisper, mock_whisper_model):
        """Test successful initialization."""
        mock_whisper.load_model.return_value = mock_whisper_model
        backend = LocalWhisperBackend(model_name="base")

        assert backend.model_name == "base"
        assert backend.model == mock_whisper_model
        mock_whisper.load_model.assert_called_once_with("base")

    def test_init_import_error(self):
        """Test error when whisper not installed."""
        with patch.dict("sys.modules", {"whisper": None}):
            with pytest.raises(ImportError, match="openai-whisper not installed"):
                LocalWhisperBackend(model_name="base")

    @patch("app.transcription_backends.whisper")
    def test_transcribe_success(
        self, mock_whisper, sample_audio_file, mock_whisper_model, mock_transcription_result
    ):
        """Test successful transcription."""
        mock_whisper.load_model.return_value = mock_whisper_model
        mock_whisper_model.transcribe.return_value = mock_transcription_result

        backend = LocalWhisperBackend(model_name="base")
        result = backend.transcribe(sample_audio_file, language="en")

        assert result["text"] == mock_transcription_result["text"]
        mock_whisper_model.transcribe.assert_called_once_with(
            str(sample_audio_file), language="en", word_timestamps=True
        )

    @patch("app.transcription_backends.whisper")
    def test_transcribe_with_progress_callback(
        self, mock_whisper, sample_audio_file, mock_whisper_model, mock_transcription_result, mock_progress_callback
    ):
        """Test transcription with progress callback."""
        mock_whisper.load_model.return_value = mock_whisper_model
        mock_whisper_model.transcribe.return_value = mock_transcription_result

        backend = LocalWhisperBackend(model_name="base")
        result = backend.transcribe(
            sample_audio_file, language="en", progress_callback=mock_progress_callback
        )

        # Progress callback should have been called
        assert mock_progress_callback.call_count > 0
