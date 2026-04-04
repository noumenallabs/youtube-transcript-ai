"""Unit tests for app factory."""

import pytest
from unittest.mock import MagicMock, patch

from app.factory import AppFactory
from app.downloader import VideoDownloader
from app.transcriber import Transcriber
from app.playlist import PlaylistManager
from app.ui import ProgressRenderer
from app.processor import VideoProcessor


class TestAppFactory:
    """Tests for AppFactory class."""

    def test_create_video_downloader(self):
        """Test creating a VideoDownloader instance."""
        downloader = AppFactory.create_video_downloader()
        assert isinstance(downloader, VideoDownloader)

    def test_create_transcriber_default(self):
        """Test creating a Transcriber with default settings."""
        transcriber = AppFactory.create_transcriber()
        assert isinstance(transcriber, Transcriber)

    def test_create_transcriber_with_backend(self):
        """Test creating a Transcriber with specific backend."""
        transcriber = AppFactory.create_transcriber(backend="mlx", model="base")
        assert isinstance(transcriber, Transcriber)
        assert transcriber.backend_type == "mlx"
        assert transcriber.model_name == "base"

    def test_create_playlist_manager(self):
        """Test creating a PlaylistManager instance."""
        manager = AppFactory.create_playlist_manager()
        assert isinstance(manager, PlaylistManager)

    def test_create_progress_renderer(self):
        """Test creating a ProgressRenderer instance."""
        renderer = AppFactory.create_progress_renderer()
        assert isinstance(renderer, ProgressRenderer)

    def test_create_progress_renderer_with_console(self):
        """Test creating a ProgressRenderer with custom console."""
        mock_console = MagicMock()
        renderer = AppFactory.create_progress_renderer(console=mock_console)
        assert isinstance(renderer, ProgressRenderer)
        assert renderer.console is mock_console

    def test_create_processor_with_defaults(self):
        """Test creating a VideoProcessor with all defaults."""
        processor = AppFactory.create_processor()
        assert isinstance(processor, VideoProcessor)
        assert isinstance(processor.downloader, VideoDownloader)
        assert isinstance(processor.transcriber, Transcriber)
        assert isinstance(processor.manager, PlaylistManager)
        assert isinstance(processor.renderer, ProgressRenderer)

    def test_create_processor_with_backend_options(self):
        """Test creating a VideoProcessor with backend options."""
        processor = AppFactory.create_processor(backend="mlx", model="base")
        assert isinstance(processor, VideoProcessor)
        assert processor.transcriber.backend_type == "mlx"
        assert processor.transcriber.model_name == "base"

    def test_create_processor_with_injected_dependencies(self):
        """Test creating a VideoProcessor with injected dependencies."""
        mock_downloader = MagicMock(spec=VideoDownloader)
        mock_transcriber = MagicMock(spec=Transcriber)
        mock_manager = MagicMock(spec=PlaylistManager)
        mock_renderer = MagicMock(spec=ProgressRenderer)

        processor = AppFactory.create_processor(
            downloader=mock_downloader,
            transcriber=mock_transcriber,
            manager=mock_manager,
            renderer=mock_renderer,
        )

        assert processor.downloader is mock_downloader
        assert processor.transcriber is mock_transcriber
        assert processor.manager is mock_manager
        assert processor.renderer is mock_renderer

    def test_create_processor_partial_injection(self):
        """Test creating a VideoProcessor with partial dependency injection."""
        mock_transcriber = MagicMock(spec=Transcriber)

        processor = AppFactory.create_processor(
            transcriber=mock_transcriber,
        )

        # Injected dependency
        assert processor.transcriber is mock_transcriber

        # Created defaults
        assert isinstance(processor.downloader, VideoDownloader)
        assert isinstance(processor.manager, PlaylistManager)
        assert isinstance(processor.renderer, ProgressRenderer)
