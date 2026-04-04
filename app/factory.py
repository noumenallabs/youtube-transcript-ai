"""Factory for creating app components with proper dependency injection."""

import logging
from typing import Optional

from rich.console import Console

from app.downloader import VideoDownloader
from app.transcriber import Transcriber
from app.playlist import PlaylistManager
from app.workflow import VideoWorkflow
from app.processor import VideoProcessor
from app.ui import ProgressRenderer, IProgressReporter

logger = logging.getLogger(__name__)


class AppFactory:
    """Factory for creating app components with proper DI."""

    @staticmethod
    def create_video_downloader() -> VideoDownloader:
        """
        Create a VideoDownloader instance.

        Returns:
            VideoDownloader instance
        """
        return VideoDownloader()

    @staticmethod
    def create_transcriber(backend: Optional[str] = None, model: Optional[str] = None) -> Transcriber:
        """
        Create a Transcriber instance.

        Args:
            backend: Backend type (mlx, openai, groq, local)
            model: Whisper model name

        Returns:
            Transcriber instance
        """
        return Transcriber(backend_type=backend, model_name=model)

    @staticmethod
    def create_playlist_manager() -> PlaylistManager:
        """
        Create a PlaylistManager instance.

        Returns:
            PlaylistManager instance
        """
        return PlaylistManager()

    @staticmethod
    def create_progress_renderer(console: Optional[Console] = None) -> ProgressRenderer:
        """
        Create a ProgressRenderer instance.

        Args:
            console: Optional Rich Console instance

        Returns:
            ProgressRenderer instance
        """
        return ProgressRenderer(console=console)

    @staticmethod
    def create_workflow(
        backend: Optional[str] = None,
        model: Optional[str] = None,
        downloader: Optional[VideoDownloader] = None,
        transcriber: Optional[Transcriber] = None,
        manager: Optional[PlaylistManager] = None,
    ) -> VideoWorkflow:
        """
        Create a VideoWorkflow with all dependencies wired.

        Args:
            backend: Transcription backend type
            model: Whisper model name
            downloader: Optional VideoDownloader instance
            transcriber: Optional Transcriber instance
            manager: Optional PlaylistManager instance

        Returns:
            Fully configured VideoWorkflow instance
        """
        # Create dependencies if not provided
        if downloader is None:
            downloader = AppFactory.create_video_downloader()

        if transcriber is None:
            transcriber = AppFactory.create_transcriber(backend=backend, model=model)

        if manager is None:
            manager = AppFactory.create_playlist_manager()

        # Create workflow with injected dependencies
        workflow = VideoWorkflow(
            downloader=downloader,
            transcriber=transcriber,
            manager=manager,
        )

        logger.info("Created VideoWorkflow with dependency injection")
        return workflow

    @staticmethod
    def create_processor(
        backend: Optional[str] = None,
        model: Optional[str] = None,
        workflow: Optional[VideoWorkflow] = None,
        renderer: Optional[ProgressRenderer] = None,
    ) -> VideoProcessor:
        """
        Create a VideoProcessor with all dependencies wired.

        Args:
            backend: Transcription backend type (used if workflow not provided)
            model: Whisper model name (used if workflow not provided)
            workflow: Optional VideoWorkflow instance
            renderer: Optional ProgressRenderer instance

        Returns:
            Fully configured VideoProcessor instance
        """
        # Create dependencies if not provided
        if workflow is None:
            workflow = AppFactory.create_workflow(backend=backend, model=model)

        if renderer is None:
            renderer = AppFactory.create_progress_renderer()

        # Create processor with injected dependencies
        processor = VideoProcessor(
            workflow=workflow,
            renderer=renderer,
        )

        logger.info("Created VideoProcessor with dependency injection")
        return processor
