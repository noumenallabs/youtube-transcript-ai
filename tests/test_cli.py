"""Unit tests for CLI commands in main.py."""

import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch, call
from click.testing import CliRunner

from main import cli, setup_logging
from app.models import VideoStatus


class TestSetupLogging:
    """Tests for logging setup."""

    def test_setup_logging_default(self, test_settings, monkeypatch):
        """Test logging setup with default verbosity."""
        monkeypatch.setattr("config.settings", test_settings)

        with patch("logging.basicConfig") as mock_basic_config:
            setup_logging(verbose=False)

            mock_basic_config.assert_called_once()
            call_kwargs = mock_basic_config.call_args[1]
            assert call_kwargs["level"] == 20  # logging.INFO

    def test_setup_logging_verbose(self, test_settings, monkeypatch):
        """Test logging setup with verbose flag."""
        monkeypatch.setattr("config.settings", test_settings)

        with patch("logging.basicConfig") as mock_basic_config:
            setup_logging(verbose=True)

            mock_basic_config.assert_called_once()
            call_kwargs = mock_basic_config.call_args[1]
            assert call_kwargs["level"] == 10  # logging.DEBUG


class TestCLIGroup:
    """Tests for main CLI group."""

    def test_cli_version(self):
        """Test --version flag."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])

        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_cli_verbose_flag(self):
        """Test --verbose flag."""
        runner = CliRunner()

        with patch("main.setup_logging") as mock_setup, \
             patch("main.ensure_directories"):
            result = runner.invoke(cli, ["--verbose", "config"])

            mock_setup.assert_called_once_with(True)

    def test_cli_without_verbose(self):
        """Test CLI without verbose flag."""
        runner = CliRunner()

        with patch("main.setup_logging") as mock_setup, \
             patch("main.ensure_directories"):
            result = runner.invoke(cli, ["config"])

            mock_setup.assert_called_once_with(False)

    def test_cli_ensures_directories(self):
        """Test that CLI ensures directories exist."""
        runner = CliRunner()

        with patch("main.setup_logging"), \
             patch("main.ensure_directories") as mock_ensure:
            result = runner.invoke(cli, ["config"])

            mock_ensure.assert_called_once()


class TestTranscribeCommand:
    """Tests for transcribe command."""

    def test_transcribe_with_valid_url(self, sample_playlist):
        """Test transcribe command with valid playlist URL."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["transcribe", "https://youtube.com/playlist?list=test"])

            assert result.exit_code == 0
            mock_processor.process_playlist.assert_called_once_with("https://youtube.com/playlist?list=test")

    def test_transcribe_handles_keyboard_interrupt(self):
        """Test transcribe handles KeyboardInterrupt gracefully."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor.process_playlist.side_effect = KeyboardInterrupt()
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["transcribe", "https://youtube.com/playlist?list=test"])

            assert result.exit_code == 0
            assert "Interrupted by user" in result.output
            assert "resume" in result.output

    def test_transcribe_handles_exception(self):
        """Test transcribe handles exceptions."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor.process_playlist.side_effect = Exception("Network error")
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["transcribe", "https://youtube.com/playlist?list=test"])

            assert result.exit_code == 1
            assert "Error:" in result.output
            assert "Network error" in result.output

    def test_transcribe_requires_url_argument(self):
        """Test transcribe command requires URL argument."""
        runner = CliRunner()

        result = runner.invoke(cli, ["transcribe"])

        assert result.exit_code != 0
        assert "Missing argument" in result.output or "Error" in result.output

    def test_transcribe_with_invalid_url_format(self):
        """Test transcribe with invalid URL format."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor.process_playlist.side_effect = ValueError("Invalid URL")
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["transcribe", "not-a-url"])

            assert result.exit_code == 1
            assert "Error:" in result.output


class TestResumeCommand:
    """Tests for resume command."""

    def test_resume_with_state(self):
        """Test resume command when state exists."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["resume"])

            assert result.exit_code == 0
            mock_processor.resume.assert_called_once()

    def test_resume_without_state(self):
        """Test resume command when no state exists."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor.resume.side_effect = Exception("No active playlist found")
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["resume"])

            assert result.exit_code == 1
            assert "Error:" in result.output
            assert "No active playlist found" in result.output

    def test_resume_handles_keyboard_interrupt(self):
        """Test resume handles KeyboardInterrupt gracefully."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor.resume.side_effect = KeyboardInterrupt()
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["resume"])

            assert result.exit_code == 0
            assert "Interrupted by user" in result.output

    def test_resume_handles_exception(self):
        """Test resume handles exceptions."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor.resume.side_effect = Exception("Processing error")
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["resume"])

            assert result.exit_code == 1
            assert "Error:" in result.output
            assert "Processing error" in result.output


class TestStatusCommand:
    """Tests for status command."""

    def test_status_with_active_playlist(self):
        """Test status command when playlist is active."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["status"])

            assert result.exit_code == 0
            mock_processor.get_status.assert_called_once()

    def test_status_without_playlist(self):
        """Test status command when no playlist is active."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            # get_status should not raise error, just print message
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["status"])

            assert result.exit_code == 0
            mock_processor.get_status.assert_called_once()

    def test_status_handles_exception(self):
        """Test status handles exceptions."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor.get_status.side_effect = Exception("State file corrupted")
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["status"])

            assert result.exit_code == 1
            assert "Error:" in result.output
            assert "State file corrupted" in result.output


class TestResetCommand:
    """Tests for reset command."""

    def test_reset_with_confirmation(self):
        """Test reset command with user confirmation."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor_class.return_value = mock_processor

            # Simulate user confirming with 'y'
            result = runner.invoke(cli, ["reset"], input="y\n")

            assert result.exit_code == 0
            mock_processor.reset.assert_called_once()

    def test_reset_without_confirmation(self):
        """Test reset command when user declines."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor_class.return_value = mock_processor

            # Simulate user declining with 'n'
            result = runner.invoke(cli, ["reset"], input="n\n")

            assert result.exit_code == 1
            mock_processor.reset.assert_not_called()

    def test_reset_with_abort_flag(self):
        """Test reset command with --abort flag to skip confirmation."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["reset", "--yes"])

            # Command should execute without prompting
            mock_processor.reset.assert_called_once()

    def test_reset_handles_exception(self):
        """Test reset handles exceptions."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor.reset.side_effect = Exception("Failed to delete state")
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["reset"], input="y\n")

            assert result.exit_code == 1
            assert "Error:" in result.output
            assert "Failed to delete state" in result.output

    def test_reset_deletes_state_file(self):
        """Test that reset deletes state file."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["reset"], input="y\n")

            # Verify reset was called
            mock_processor.reset.assert_called_once()


class TestRetryFailedCommand:
    """Tests for retry_failed command."""

    def test_retry_failed_with_failed_videos(self):
        """Test retry_failed command with failed videos."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["retry-failed"])

            assert result.exit_code == 0
            mock_processor.retry_failed.assert_called_once()

    def test_retry_failed_without_failed_videos(self):
        """Test retry_failed when no failed videos exist."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["retry-failed"])

            assert result.exit_code == 0
            mock_processor.retry_failed.assert_called_once()

    def test_retry_failed_handles_keyboard_interrupt(self):
        """Test retry_failed handles KeyboardInterrupt gracefully."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor.retry_failed.side_effect = KeyboardInterrupt()
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["retry-failed"])

            assert result.exit_code == 0
            assert "Interrupted by user" in result.output

    def test_retry_failed_handles_exception(self):
        """Test retry_failed handles exceptions."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor.retry_failed.side_effect = Exception("Processing error")
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["retry-failed"])

            assert result.exit_code == 1
            assert "Error:" in result.output
            assert "Processing error" in result.output


class TestConfigCommand:
    """Tests for config command."""

    def test_config_displays_settings(self, test_settings, monkeypatch):
        """Test config command displays current configuration."""
        monkeypatch.setattr("main.settings", test_settings)
        runner = CliRunner()

        result = runner.invoke(cli, ["config"])

        assert result.exit_code == 0
        assert "Current Configuration" in result.output
        assert "Transcription Backend" in result.output
        assert "Paths" in result.output
        assert "Download Settings" in result.output

    def test_config_shows_backend_info(self, test_settings, monkeypatch):
        """Test config shows backend information."""
        test_settings.WHISPER_BACKEND = "mlx"
        test_settings.WHISPER_MODEL = "base"
        monkeypatch.setattr("main.settings", test_settings)
        runner = CliRunner()

        result = runner.invoke(cli, ["config"])

        assert result.exit_code == 0
        assert "mlx" in result.output
        assert "base" in result.output

    def test_config_shows_openai_api_key_status(self, test_settings, monkeypatch):
        """Test config shows OpenAI API key status."""
        test_settings.WHISPER_BACKEND = "openai"
        test_settings.OPENAI_API_KEY = "test-key"
        monkeypatch.setattr("main.settings", test_settings)
        runner = CliRunner()

        result = runner.invoke(cli, ["config"])

        assert result.exit_code == 0
        assert "OpenAI API Key" in result.output
        assert "✓ Set" in result.output

    def test_config_shows_openai_api_key_not_set(self, test_settings, monkeypatch):
        """Test config shows when OpenAI API key is not set."""
        test_settings.WHISPER_BACKEND = "openai"
        test_settings.OPENAI_API_KEY = None
        monkeypatch.setattr("main.settings", test_settings)
        runner = CliRunner()

        result = runner.invoke(cli, ["config"])

        assert result.exit_code == 0
        assert "OpenAI API Key" in result.output
        assert "✗ Not set" in result.output

    def test_config_shows_groq_api_key_status(self, test_settings, monkeypatch):
        """Test config shows Groq API key status."""
        test_settings.WHISPER_BACKEND = "groq"
        test_settings.GROQ_API_KEY = "test-key"
        monkeypatch.setattr("main.settings", test_settings)
        runner = CliRunner()

        result = runner.invoke(cli, ["config"])

        assert result.exit_code == 0
        assert "Groq API Key" in result.output
        assert "✓ Set" in result.output

    def test_config_shows_groq_api_key_not_set(self, test_settings, monkeypatch):
        """Test config shows when Groq API key is not set."""
        test_settings.WHISPER_BACKEND = "groq"
        test_settings.GROQ_API_KEY = None
        monkeypatch.setattr("main.settings", test_settings)
        runner = CliRunner()

        result = runner.invoke(cli, ["config"])

        assert result.exit_code == 0
        assert "Groq API Key" in result.output
        assert "✗ Not set" in result.output

    def test_config_shows_paths(self, test_settings, monkeypatch):
        """Test config shows all configured paths."""
        monkeypatch.setattr("main.settings", test_settings)
        runner = CliRunner()

        result = runner.invoke(cli, ["config"])

        assert result.exit_code == 0
        assert "Output Directory" in result.output
        assert "Temp Directory" in result.output
        assert "State File" in result.output
        assert "Log File" in result.output

    def test_config_shows_download_settings(self, test_settings, monkeypatch):
        """Test config shows download settings."""
        test_settings.AUDIO_FORMAT = "m4a"
        test_settings.AUDIO_QUALITY = "192"
        monkeypatch.setattr("main.settings", test_settings)
        runner = CliRunner()

        result = runner.invoke(cli, ["config"])

        assert result.exit_code == 0
        assert "Audio Format" in result.output
        assert "m4a" in result.output
        assert "Audio Quality" in result.output
        assert "192" in result.output

    def test_config_shows_processing_settings(self, test_settings, monkeypatch):
        """Test config shows processing settings."""
        test_settings.MAX_RETRIES = 3
        test_settings.DELETE_AUDIO_AFTER_TRANSCRIPTION = True
        monkeypatch.setattr("main.settings", test_settings)
        runner = CliRunner()

        result = runner.invoke(cli, ["config"])

        assert result.exit_code == 0
        assert "Max Retries" in result.output
        assert "3" in result.output
        assert "Delete Audio" in result.output
        assert "True" in result.output

    def test_config_shows_output_formats(self, test_settings, monkeypatch):
        """Test config shows output format settings."""
        test_settings.SAVE_TEXT = True
        test_settings.SAVE_VTT = True
        test_settings.SAVE_SRT = False
        monkeypatch.setattr("main.settings", test_settings)
        runner = CliRunner()

        result = runner.invoke(cli, ["config"])

        assert result.exit_code == 0
        assert "Output Formats" in result.output
        assert "Text" in result.output
        assert "VTT" in result.output
        assert "SRT" in result.output

    def test_config_shows_language_setting(self, test_settings, monkeypatch):
        """Test config shows language setting."""
        test_settings.WHISPER_LANGUAGE = "en"
        monkeypatch.setattr("main.settings", test_settings)
        runner = CliRunner()

        result = runner.invoke(cli, ["config"])

        assert result.exit_code == 0
        assert "Language" in result.output
        assert "en" in result.output

    def test_config_shows_auto_detect_language(self, test_settings, monkeypatch):
        """Test config shows auto-detect when language is None."""
        test_settings.WHISPER_LANGUAGE = None
        monkeypatch.setattr("main.settings", test_settings)
        runner = CliRunner()

        result = runner.invoke(cli, ["config"])

        assert result.exit_code == 0
        assert "auto-detect" in result.output


class TestCLIIntegration:
    """Integration tests for CLI commands."""

    def test_transcribe_then_status(self, sample_playlist):
        """Test transcribe command followed by status."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor_class.return_value = mock_processor

            # Run transcribe
            result1 = runner.invoke(cli, ["transcribe", "https://youtube.com/playlist?list=test"])
            assert result1.exit_code == 0

            # Run status
            result2 = runner.invoke(cli, ["status"])
            assert result2.exit_code == 0

    def test_transcribe_interrupt_resume(self):
        """Test interrupting transcribe and then resuming."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor_class.return_value = mock_processor

            # Simulate interrupt
            mock_processor.process_playlist.side_effect = KeyboardInterrupt()
            result1 = runner.invoke(cli, ["transcribe", "https://youtube.com/playlist?list=test"])
            assert result1.exit_code == 0
            assert "resume" in result1.output

            # Resume
            mock_processor.process_playlist.side_effect = None
            result2 = runner.invoke(cli, ["resume"])
            assert result2.exit_code == 0

    def test_reset_clears_state(self):
        """Test reset command clears state."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["reset"], input="y\n")

            assert result.exit_code == 0
            mock_processor.reset.assert_called_once()

    def test_all_commands_initialize_processor(self):
        """Test that all commands properly initialize VideoProcessor."""
        runner = CliRunner()
        commands = ["transcribe", "resume", "status", "retry-failed"]

        for cmd in commands:
            with patch("main.VideoProcessor") as mock_processor_class:
                mock_processor = MagicMock()
                mock_processor_class.return_value = mock_processor

                args = [cmd]
                if cmd == "transcribe":
                    args.append("https://youtube.com/playlist?list=test")

                result = runner.invoke(cli, args)

                # Should create processor instance
                mock_processor_class.assert_called()


class TestErrorHandling:
    """Tests for error handling across commands."""

    def test_missing_api_key_error(self):
        """Test handling of missing API key error."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor.process_playlist.side_effect = ValueError("OpenAI API key not configured")
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["transcribe", "https://youtube.com/playlist?list=test"])

            assert result.exit_code == 1
            assert "Error:" in result.output
            assert "API key" in result.output

    def test_network_error_handling(self):
        """Test handling of network errors."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor.process_playlist.side_effect = Exception("Network connection failed")
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["transcribe", "https://youtube.com/playlist?list=test"])

            assert result.exit_code == 1
            assert "Error:" in result.output
            assert "Network connection failed" in result.output

    def test_file_system_error_handling(self):
        """Test handling of file system errors."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor.reset.side_effect = PermissionError("Cannot delete state file")
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["reset"], input="y\n")

            assert result.exit_code == 1
            assert "Error:" in result.output

    def test_invalid_state_file_error(self):
        """Test handling of corrupted state file."""
        runner = CliRunner()

        with patch("main.VideoProcessor") as mock_processor_class:
            mock_processor = MagicMock()
            mock_processor.resume.side_effect = ValueError("Invalid state file format")
            mock_processor_class.return_value = mock_processor

            result = runner.invoke(cli, ["resume"])

            assert result.exit_code == 1
            assert "Error:" in result.output
            assert "Invalid state file" in result.output
