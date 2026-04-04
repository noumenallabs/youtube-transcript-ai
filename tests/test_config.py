"""Unit tests for configuration settings."""

import os
import pytest
from pathlib import Path
from pydantic import ValidationError

from config import Settings, ensure_directories


class TestSettings:
    """Tests for Settings model."""

    def test_settings_creation_with_defaults(self):
        """Test creating Settings with default values."""
        settings = Settings()

        assert settings.OUTPUT_DIR == Path("outputs")
        assert settings.TEMP_DIR == Path("tmp")
        assert settings.STATE_FILE == Path("state.json")
        assert settings.LOG_FILE == Path("transcript.log")
        assert settings.WHISPER_BACKEND == "mlx"
        assert settings.WHISPER_MODEL == "mlx-community/whisper-large-v3-turbo"
        assert settings.WHISPER_LANGUAGE == "en"
        assert settings.OPENAI_API_KEY == ""
        assert settings.GROQ_API_KEY == ""
        assert settings.AUDIO_FORMAT == "m4a"
        assert settings.AUDIO_QUALITY == "192"
        assert settings.MAX_RETRIES == 1
        assert settings.DELETE_AUDIO_AFTER_TRANSCRIPTION is True
        assert settings.SAVE_TEXT is True
        assert settings.SAVE_VTT is True
        assert settings.SAVE_SRT is False

    def test_settings_creation_with_custom_values(self, temp_dir):
        """Test creating Settings with custom values."""
        settings = Settings(
            OUTPUT_DIR=temp_dir / "custom_output",
            TEMP_DIR=temp_dir / "custom_tmp",
            STATE_FILE=temp_dir / "custom_state.json",
            LOG_FILE=temp_dir / "custom.log",
            WHISPER_BACKEND="openai",
            WHISPER_MODEL="whisper-1",
            WHISPER_LANGUAGE="es",
            OPENAI_API_KEY="test-openai-key",
            GROQ_API_KEY="test-groq-key",
            AUDIO_FORMAT="mp3",
            AUDIO_QUALITY="256",
            MAX_RETRIES=3,
            DELETE_AUDIO_AFTER_TRANSCRIPTION=False,
            SAVE_TEXT=False,
            SAVE_VTT=False,
            SAVE_SRT=True,
        )

        assert settings.OUTPUT_DIR == temp_dir / "custom_output"
        assert settings.TEMP_DIR == temp_dir / "custom_tmp"
        assert settings.STATE_FILE == temp_dir / "custom_state.json"
        assert settings.LOG_FILE == temp_dir / "custom.log"
        assert settings.WHISPER_BACKEND == "openai"
        assert settings.WHISPER_MODEL == "whisper-1"
        assert settings.WHISPER_LANGUAGE == "es"
        assert settings.OPENAI_API_KEY == "test-openai-key"
        assert settings.GROQ_API_KEY == "test-groq-key"
        assert settings.AUDIO_FORMAT == "mp3"
        assert settings.AUDIO_QUALITY == "256"
        assert settings.MAX_RETRIES == 3
        assert settings.DELETE_AUDIO_AFTER_TRANSCRIPTION is False
        assert settings.SAVE_TEXT is False
        assert settings.SAVE_VTT is False
        assert settings.SAVE_SRT is True

    def test_settings_with_path_strings(self):
        """Test Settings accepts string paths and converts to Path."""
        settings = Settings(
            OUTPUT_DIR="outputs_str",
            TEMP_DIR="tmp_str",
            STATE_FILE="state_str.json",
            LOG_FILE="log_str.log",
        )

        assert isinstance(settings.OUTPUT_DIR, Path)
        assert isinstance(settings.TEMP_DIR, Path)
        assert isinstance(settings.STATE_FILE, Path)
        assert isinstance(settings.LOG_FILE, Path)
        assert settings.OUTPUT_DIR == Path("outputs_str")
        assert settings.TEMP_DIR == Path("tmp_str")

    @pytest.mark.parametrize("backend,expected", [
        ("mlx", "mlx"),
        ("openai", "openai"),
        ("groq", "groq"),
        ("local", "local"),
        ("MLX", "MLX"),  # Case should be preserved
        ("OpenAI", "OpenAI"),
    ])
    def test_settings_backend_values(self, backend, expected):
        """Test Settings accepts various backend values."""
        settings = Settings(WHISPER_BACKEND=backend)
        assert settings.WHISPER_BACKEND == expected

    @pytest.mark.parametrize("format,expected", [
        ("m4a", "m4a"),
        ("mp3", "mp3"),
        ("wav", "wav"),
        ("flac", "flac"),
    ])
    def test_settings_audio_format_values(self, format, expected):
        """Test Settings accepts various audio format values."""
        settings = Settings(AUDIO_FORMAT=format)
        assert settings.AUDIO_FORMAT == expected

    @pytest.mark.parametrize("quality", ["128", "192", "256", "320"])
    def test_settings_audio_quality_values(self, quality):
        """Test Settings accepts various audio quality values."""
        settings = Settings(AUDIO_QUALITY=quality)
        assert settings.AUDIO_QUALITY == quality

    @pytest.mark.parametrize("language,expected", [
        ("en", "en"),
        ("es", "es"),
        ("fr", "fr"),
        ("de", "de"),
        ("", ""),  # Empty for auto-detect
    ])
    def test_settings_language_values(self, language, expected):
        """Test Settings accepts various language values."""
        settings = Settings(WHISPER_LANGUAGE=language)
        assert settings.WHISPER_LANGUAGE == expected

    @pytest.mark.parametrize("retries", [0, 1, 2, 3, 5, 10])
    def test_settings_max_retries_values(self, retries):
        """Test Settings accepts various MAX_RETRIES values."""
        settings = Settings(MAX_RETRIES=retries)
        assert settings.MAX_RETRIES == retries

    def test_settings_boolean_flags(self):
        """Test all boolean settings can be toggled."""
        settings = Settings(
            DELETE_AUDIO_AFTER_TRANSCRIPTION=False,
            SAVE_TEXT=False,
            SAVE_VTT=False,
            SAVE_SRT=False,
        )

        assert settings.DELETE_AUDIO_AFTER_TRANSCRIPTION is False
        assert settings.SAVE_TEXT is False
        assert settings.SAVE_VTT is False
        assert settings.SAVE_SRT is False

        settings2 = Settings(
            DELETE_AUDIO_AFTER_TRANSCRIPTION=True,
            SAVE_TEXT=True,
            SAVE_VTT=True,
            SAVE_SRT=True,
        )

        assert settings2.DELETE_AUDIO_AFTER_TRANSCRIPTION is True
        assert settings2.SAVE_TEXT is True
        assert settings2.SAVE_VTT is True
        assert settings2.SAVE_SRT is True

    def test_settings_environment_variable_loading(self, monkeypatch):
        """Test Settings loads from environment variables."""
        monkeypatch.setenv("OUTPUT_DIR", "/custom/output")
        monkeypatch.setenv("WHISPER_BACKEND", "groq")
        monkeypatch.setenv("WHISPER_MODEL", "whisper-large-v3")
        monkeypatch.setenv("WHISPER_LANGUAGE", "fr")
        monkeypatch.setenv("OPENAI_API_KEY", "env-openai-key")
        monkeypatch.setenv("GROQ_API_KEY", "env-groq-key")
        monkeypatch.setenv("AUDIO_FORMAT", "mp3")
        monkeypatch.setenv("AUDIO_QUALITY", "320")
        monkeypatch.setenv("MAX_RETRIES", "5")
        monkeypatch.setenv("DELETE_AUDIO_AFTER_TRANSCRIPTION", "false")
        monkeypatch.setenv("SAVE_TEXT", "false")
        monkeypatch.setenv("SAVE_VTT", "false")
        monkeypatch.setenv("SAVE_SRT", "true")

        settings = Settings()

        assert settings.OUTPUT_DIR == Path("/custom/output")
        assert settings.WHISPER_BACKEND == "groq"
        assert settings.WHISPER_MODEL == "whisper-large-v3"
        assert settings.WHISPER_LANGUAGE == "fr"
        assert settings.OPENAI_API_KEY == "env-openai-key"
        assert settings.GROQ_API_KEY == "env-groq-key"
        assert settings.AUDIO_FORMAT == "mp3"
        assert settings.AUDIO_QUALITY == "320"
        assert settings.MAX_RETRIES == 5
        assert settings.DELETE_AUDIO_AFTER_TRANSCRIPTION is False
        assert settings.SAVE_TEXT is False
        assert settings.SAVE_VTT is False
        assert settings.SAVE_SRT is True

    def test_settings_case_sensitive(self, monkeypatch):
        """Test Settings is case sensitive for environment variables."""
        # Lowercase should NOT be loaded
        monkeypatch.setenv("output_dir", "/lowercase/output")
        monkeypatch.setenv("whisper_backend", "openai")

        settings = Settings()

        # Should use defaults, not the lowercase env vars
        assert settings.OUTPUT_DIR == Path("outputs")
        assert settings.WHISPER_BACKEND == "mlx"

    def test_settings_empty_api_keys(self):
        """Test Settings with empty API keys (default)."""
        settings = Settings()

        assert settings.OPENAI_API_KEY == ""
        assert settings.GROQ_API_KEY == ""

    def test_settings_with_api_keys(self):
        """Test Settings with API keys provided."""
        settings = Settings(
            OPENAI_API_KEY="sk-test-openai-key-12345",
            GROQ_API_KEY="gsk-test-groq-key-67890",
        )

        assert settings.OPENAI_API_KEY == "sk-test-openai-key-12345"
        assert settings.GROQ_API_KEY == "gsk-test-groq-key-67890"

    def test_settings_path_expansion(self, temp_dir, monkeypatch):
        """Test Settings handles path expansion."""
        # Test with absolute paths
        settings = Settings(
            OUTPUT_DIR=temp_dir / "outputs",
            TEMP_DIR=temp_dir / "tmp",
        )

        assert settings.OUTPUT_DIR.is_absolute() == temp_dir.is_absolute()
        assert str(settings.OUTPUT_DIR).startswith(str(temp_dir))

    def test_settings_relative_paths(self):
        """Test Settings with relative paths."""
        settings = Settings(
            OUTPUT_DIR="./outputs",
            TEMP_DIR="./tmp",
            STATE_FILE="./state.json",
        )

        assert settings.OUTPUT_DIR == Path("./outputs")
        assert settings.TEMP_DIR == Path("./tmp")
        assert settings.STATE_FILE == Path("./state.json")

    def test_settings_invalid_max_retries_type(self):
        """Test Settings validates MAX_RETRIES type."""
        with pytest.raises(ValidationError):
            Settings(MAX_RETRIES="not_a_number")

    def test_settings_negative_max_retries(self):
        """Test Settings with negative MAX_RETRIES."""
        # Pydantic will accept negative integers if no validator prevents it
        # This tests current behavior - may want to add validation
        settings = Settings(MAX_RETRIES=-1)
        assert settings.MAX_RETRIES == -1

    def test_settings_invalid_boolean_type(self):
        """Test Settings validates boolean types."""
        with pytest.raises(ValidationError):
            Settings(DELETE_AUDIO_AFTER_TRANSCRIPTION="not_a_bool")

    def test_settings_string_to_boolean_coercion(self):
        """Test Settings coerces string to boolean correctly."""
        settings = Settings(
            DELETE_AUDIO_AFTER_TRANSCRIPTION="false",
            SAVE_TEXT="true",
        )

        assert settings.DELETE_AUDIO_AFTER_TRANSCRIPTION is False
        assert settings.SAVE_TEXT is True

    def test_settings_model_dump(self):
        """Test Settings can be dumped to dict."""
        settings = Settings(
            WHISPER_BACKEND="openai",
            OPENAI_API_KEY="test-key",
        )

        data = settings.model_dump()

        assert isinstance(data, dict)
        assert data["WHISPER_BACKEND"] == "openai"
        assert data["OPENAI_API_KEY"] == "test-key"
        # Paths should be converted to Path objects
        assert isinstance(data["OUTPUT_DIR"], Path)

    def test_settings_model_copy(self):
        """Test Settings can be copied."""
        settings1 = Settings(
            WHISPER_BACKEND="openai",
            OPENAI_API_KEY="test-key",
        )

        settings2 = settings1.model_copy()

        assert settings2.WHISPER_BACKEND == settings1.WHISPER_BACKEND
        assert settings2.OPENAI_API_KEY == settings1.OPENAI_API_KEY
        assert settings2 is not settings1

    def test_settings_model_copy_with_update(self):
        """Test Settings can be copied with updates."""
        settings1 = Settings(WHISPER_BACKEND="mlx")
        settings2 = settings1.model_copy(update={"WHISPER_BACKEND": "openai"})

        assert settings1.WHISPER_BACKEND == "mlx"
        assert settings2.WHISPER_BACKEND == "openai"


class TestEnsureDirectories:
    """Tests for ensure_directories function."""

    def test_ensure_directories_creates_output_dir(self, temp_dir, monkeypatch):
        """Test ensure_directories creates OUTPUT_DIR."""
        from config import settings

        output_dir = temp_dir / "test_outputs"
        monkeypatch.setattr(settings, "OUTPUT_DIR", output_dir)

        assert not output_dir.exists()
        ensure_directories()
        assert output_dir.exists()
        assert output_dir.is_dir()

    def test_ensure_directories_creates_temp_dir(self, temp_dir, monkeypatch):
        """Test ensure_directories creates TEMP_DIR."""
        from config import settings

        temp_dir_path = temp_dir / "test_tmp"
        monkeypatch.setattr(settings, "TEMP_DIR", temp_dir_path)

        assert not temp_dir_path.exists()
        ensure_directories()
        assert temp_dir_path.exists()
        assert temp_dir_path.is_dir()

    def test_ensure_directories_creates_both_dirs(self, temp_dir, monkeypatch):
        """Test ensure_directories creates both directories."""
        from config import settings

        output_dir = temp_dir / "test_outputs"
        temp_dir_path = temp_dir / "test_tmp"

        monkeypatch.setattr(settings, "OUTPUT_DIR", output_dir)
        monkeypatch.setattr(settings, "TEMP_DIR", temp_dir_path)

        assert not output_dir.exists()
        assert not temp_dir_path.exists()

        ensure_directories()

        assert output_dir.exists()
        assert temp_dir_path.exists()

    def test_ensure_directories_with_existing_dirs(self, temp_dir, monkeypatch):
        """Test ensure_directories with existing directories."""
        from config import settings

        output_dir = temp_dir / "existing_outputs"
        temp_dir_path = temp_dir / "existing_tmp"

        output_dir.mkdir(parents=True, exist_ok=True)
        temp_dir_path.mkdir(parents=True, exist_ok=True)

        monkeypatch.setattr(settings, "OUTPUT_DIR", output_dir)
        monkeypatch.setattr(settings, "TEMP_DIR", temp_dir_path)

        # Should not raise error
        ensure_directories()

        assert output_dir.exists()
        assert temp_dir_path.exists()

    def test_ensure_directories_creates_parent_dirs(self, temp_dir, monkeypatch):
        """Test ensure_directories creates parent directories."""
        from config import settings

        output_dir = temp_dir / "parent" / "child" / "outputs"
        temp_dir_path = temp_dir / "parent" / "child" / "tmp"

        monkeypatch.setattr(settings, "OUTPUT_DIR", output_dir)
        monkeypatch.setattr(settings, "TEMP_DIR", temp_dir_path)

        assert not output_dir.exists()
        assert not temp_dir_path.exists()

        ensure_directories()

        assert output_dir.exists()
        assert temp_dir_path.exists()
        assert (temp_dir / "parent" / "child").exists()

    def test_ensure_directories_idempotent(self, temp_dir, monkeypatch):
        """Test ensure_directories can be called multiple times."""
        from config import settings

        output_dir = temp_dir / "test_outputs"
        temp_dir_path = temp_dir / "test_tmp"

        monkeypatch.setattr(settings, "OUTPUT_DIR", output_dir)
        monkeypatch.setattr(settings, "TEMP_DIR", temp_dir_path)

        # Call multiple times
        ensure_directories()
        ensure_directories()
        ensure_directories()

        # Should still work
        assert output_dir.exists()
        assert temp_dir_path.exists()


class TestBackendConfiguration:
    """Tests for backend-specific configuration."""

    def test_mlx_backend_configuration(self):
        """Test MLX backend configuration."""
        settings = Settings(
            WHISPER_BACKEND="mlx",
            WHISPER_MODEL="mlx-community/whisper-large-v3-turbo",
        )

        assert settings.WHISPER_BACKEND == "mlx"
        assert settings.WHISPER_MODEL == "mlx-community/whisper-large-v3-turbo"
        # MLX doesn't require API keys
        assert settings.OPENAI_API_KEY == ""
        assert settings.GROQ_API_KEY == ""

    def test_openai_backend_configuration(self):
        """Test OpenAI backend configuration."""
        settings = Settings(
            WHISPER_BACKEND="openai",
            WHISPER_MODEL="whisper-1",
            OPENAI_API_KEY="sk-test-key",
        )

        assert settings.WHISPER_BACKEND == "openai"
        assert settings.WHISPER_MODEL == "whisper-1"
        assert settings.OPENAI_API_KEY == "sk-test-key"

    def test_groq_backend_configuration(self):
        """Test Groq backend configuration."""
        settings = Settings(
            WHISPER_BACKEND="groq",
            WHISPER_MODEL="whisper-large-v3",
            GROQ_API_KEY="gsk-test-key",
        )

        assert settings.WHISPER_BACKEND == "groq"
        assert settings.WHISPER_MODEL == "whisper-large-v3"
        assert settings.GROQ_API_KEY == "gsk-test-key"

    def test_local_backend_configuration(self):
        """Test local Whisper backend configuration."""
        settings = Settings(
            WHISPER_BACKEND="local",
            WHISPER_MODEL="base",
        )

        assert settings.WHISPER_BACKEND == "local"
        assert settings.WHISPER_MODEL == "base"
        # Local doesn't require API keys
        assert settings.OPENAI_API_KEY == ""
        assert settings.GROQ_API_KEY == ""

    def test_openai_backend_without_api_key(self):
        """Test OpenAI backend without API key (should allow but may fail at runtime)."""
        settings = Settings(
            WHISPER_BACKEND="openai",
            OPENAI_API_KEY="",
        )

        assert settings.WHISPER_BACKEND == "openai"
        assert settings.OPENAI_API_KEY == ""

    def test_groq_backend_without_api_key(self):
        """Test Groq backend without API key (should allow but may fail at runtime)."""
        settings = Settings(
            WHISPER_BACKEND="groq",
            GROQ_API_KEY="",
        )

        assert settings.WHISPER_BACKEND == "groq"
        assert settings.GROQ_API_KEY == ""


class TestOutputFormatConfiguration:
    """Tests for output format configuration."""

    def test_all_formats_enabled(self):
        """Test all output formats enabled."""
        settings = Settings(
            SAVE_TEXT=True,
            SAVE_VTT=True,
            SAVE_SRT=True,
        )

        assert settings.SAVE_TEXT is True
        assert settings.SAVE_VTT is True
        assert settings.SAVE_SRT is True

    def test_all_formats_disabled(self):
        """Test all output formats disabled."""
        settings = Settings(
            SAVE_TEXT=False,
            SAVE_VTT=False,
            SAVE_SRT=False,
        )

        assert settings.SAVE_TEXT is False
        assert settings.SAVE_VTT is False
        assert settings.SAVE_SRT is False

    def test_only_text_format(self):
        """Test only text format enabled."""
        settings = Settings(
            SAVE_TEXT=True,
            SAVE_VTT=False,
            SAVE_SRT=False,
        )

        assert settings.SAVE_TEXT is True
        assert settings.SAVE_VTT is False
        assert settings.SAVE_SRT is False

    def test_only_vtt_format(self):
        """Test only VTT format enabled."""
        settings = Settings(
            SAVE_TEXT=False,
            SAVE_VTT=True,
            SAVE_SRT=False,
        )

        assert settings.SAVE_TEXT is False
        assert settings.SAVE_VTT is True
        assert settings.SAVE_SRT is False

    def test_only_srt_format(self):
        """Test only SRT format enabled."""
        settings = Settings(
            SAVE_TEXT=False,
            SAVE_VTT=False,
            SAVE_SRT=True,
        )

        assert settings.SAVE_TEXT is False
        assert settings.SAVE_VTT is False
        assert settings.SAVE_SRT is True
