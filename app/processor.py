"""UI layer for video processing with Rich console output.

This module provides the Rich-based UI for video processing, delegating
all business logic to VideoWorkflow.
"""

import logging
from pathlib import Path

from rich.console import Console

from app.workflow import VideoWorkflow, WorkflowCallbacks
from app.models import VideoInfo, VideoStatus, PlaylistInfo
from app.ui import ProgressRenderer

logger = logging.getLogger(__name__)
console = Console()


class RichWorkflowCallbacks:
    """Rich console UI implementation of WorkflowCallbacks.

    This class bridges the VideoWorkflow callbacks to the ProgressRenderer UI.
    """

    def __init__(self, renderer: ProgressRenderer, workflow: VideoWorkflow):
        """Initialize Rich workflow callbacks.

        Args:
            renderer: ProgressRenderer instance for UI updates
            workflow: VideoWorkflow instance for state access
        """
        self.renderer = renderer
        self.workflow = workflow

    def on_playlist_fetched(self, playlist: PlaylistInfo) -> None:
        """Update UI when playlist is fetched."""
        self.renderer.print_success(f"Found: {playlist.title}")
        self.renderer.print_info(f"Videos: {playlist.total_videos}")

    def on_video_start(self, video: VideoInfo, current: int, total: int) -> None:
        """Update UI when starting a video."""
        summary = self.workflow.manager.get_summary()
        self.renderer.update_layout(video, summary)

    def on_download_start(self, video: VideoInfo) -> None:
        """Update UI when download starts."""
        self.renderer.show_download_start()
        summary = self.workflow.manager.get_summary()
        self.renderer.update_layout(video, summary)

    def on_download_progress(self, percent: float) -> None:
        """Update download progress bar."""
        self.renderer.update_download_progress(percent)

    def on_download_complete(self, video: VideoInfo, audio_path: Path) -> None:
        """Update UI when download completes."""
        self.renderer.hide_download_progress()

    def on_transcribe_start(self, video: VideoInfo) -> None:
        """Update UI when transcription starts."""
        self.renderer.show_transcribe_start()
        summary = self.workflow.manager.get_summary()
        self.renderer.update_layout(video, summary)

    def on_transcribe_progress(self, percent: float) -> None:
        """Update transcription progress bar."""
        self.renderer.update_transcribe_progress(percent)

    def on_transcribe_complete(self, video: VideoInfo, transcript_path: Path) -> None:
        """Update UI when transcription completes."""
        self.renderer.hide_transcribe_progress()

    def on_video_complete(self, video: VideoInfo) -> None:
        """Update UI when video completes."""
        current, total = self.workflow.manager.get_progress()
        self.renderer.update_overall_progress(current, total)

    def on_video_failed(self, video: VideoInfo, error: Exception) -> None:
        """Update UI when video fails."""
        current, total = self.workflow.manager.get_progress()
        self.renderer.update_overall_progress(current, total)

    def on_video_skipped(self, video: VideoInfo, reason: str) -> None:
        """Update UI when video is skipped."""
        logger.debug(f"Skipped video {video.title}: {reason}")
        current, total = self.workflow.manager.get_progress()
        self.renderer.update_overall_progress(current, total)

    def on_workflow_complete(self, summary: dict) -> None:
        """Display completion summary."""
        pass  # Summary is displayed after the live context exits

    def on_error(self, error: Exception) -> None:
        """Display error."""
        self.renderer.print_error(str(error))


class VideoProcessor:
    """Thin orchestration layer connecting VideoWorkflow to Rich UI.

    This class is responsible for:
    - Creating and managing Rich UI components
    - Connecting workflow callbacks to UI updates
    - Providing high-level command interface for CLI
    """

    def __init__(
        self,
        workflow: VideoWorkflow = None,
        renderer: ProgressRenderer = None,
    ):
        """Initialize the processor with dependency injection.

        Args:
            workflow: VideoWorkflow instance (creates default if None)
            renderer: ProgressRenderer instance (creates default if None)
        """
        self.workflow = workflow or VideoWorkflow()
        self.renderer = renderer or ProgressRenderer(console)

    def process_playlist(self, playlist_url: str) -> None:
        """Process entire playlist with Rich UI.

        Args:
            playlist_url: YouTube playlist URL
        """
        try:
            # Fetch playlist info
            console.print("[bold cyan]Fetching playlist information...[/bold cyan]")

            # Process with full UI
            self._run_with_ui(lambda cb: self.workflow.process_playlist(playlist_url, cb))

        except Exception as e:
            console.print(f"[bold red]Error:[/bold red] {e}")
            logger.error(f"Failed to process playlist: {e}", exc_info=True)
            raise

    def resume(self) -> None:
        """Resume interrupted processing with Rich UI."""
        if not self.workflow.manager.state.current_playlist:
            console.print("[yellow]No playlist to resume.[/yellow]")
            return

        console.print("[bold cyan]Resuming playlist processing...[/bold cyan]")
        self._run_with_ui(lambda cb: self.workflow.resume(cb))

    def retry_failed(self) -> None:
        """Retry only failed videos with Rich UI."""
        if not self.workflow.manager.state.current_playlist:
            console.print("[yellow]No playlist to retry.[/yellow]")
            return

        summary = self.workflow.manager.get_summary()
        failed_count = summary["failed"]

        if failed_count == 0:
            console.print("[green]No failed videos to retry.[/green]")
            return

        console.print(f"[bold cyan]Retrying {failed_count} failed videos...[/bold cyan]")
        self._run_with_ui(lambda cb: self.workflow.retry_failed(cb))

    def _run_with_ui(self, workflow_func) -> None:
        """Run workflow function with Rich UI.

        Args:
            workflow_func: Function that takes a callback and runs workflow
        """
        # Setup progress renderer
        current, total = self.workflow.manager.get_progress()
        self.renderer.create_progress_bars(total, current)
        self.renderer.setup_layout()

        # Set playlist title
        if self.workflow.manager.state.current_playlist:
            self.renderer.playlist_title = self.workflow.manager.state.current_playlist.title

        # Create callbacks
        callbacks = RichWorkflowCallbacks(self.renderer, self.workflow)

        # Run workflow with UI
        with self.renderer.start_live_display():
            workflow_func(callbacks)

        # Print completion summary
        summary = self.workflow.manager.get_summary()
        self.renderer.show_summary(summary)

    def get_status(self) -> None:
        """Print current status."""
        state_summary = self.workflow.get_state_summary()

        if not state_summary["playlist"]:
            console.print("[yellow]No active playlist.[/yellow]")
            return

        playlist = state_summary["playlist"]
        console.print(f"[bold cyan]Playlist:[/bold cyan] {playlist['title']}")

        progress = state_summary["progress"]
        console.print(
            f"[bold cyan]Progress:[/bold cyan] {progress['current']}/{progress['total']}"
        )

        current_video = state_summary["current_video"]
        if current_video:
            console.print(f"[bold cyan]Current video:[/bold cyan] {current_video['title']}")
            console.print(f"[bold cyan]Status:[/bold cyan] {current_video['status']}")

        summary = state_summary["summary"]
        self.renderer.show_summary(summary)

    def reset(self) -> None:
        """Reset state."""
        self.workflow.reset()
        console.print("[bold green]State reset successfully.[/bold green]")
