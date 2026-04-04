"""UI rendering components for progress tracking."""

import time
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.progress import (
    Progress,
    SpinnerColumn,
    TextColumn,
    BarColumn,
    TaskProgressColumn,
    TimeRemainingColumn,
    TimeElapsedColumn,
)
from rich.table import Table

from app.models import VideoInfo, VideoStatus


class IProgressReporter(ABC):
    """Abstract interface for progress reporting."""

    @abstractmethod
    def report_download_progress(self, percent: float) -> None:
        """Report download progress.

        Args:
            percent: Download progress percentage (0-100)
        """
        pass

    @abstractmethod
    def report_transcribe_progress(self, percent: float) -> None:
        """Report transcription progress.

        Args:
            percent: Transcription progress percentage (0-100)
        """
        pass

    @abstractmethod
    def report_video_complete(self, video: VideoInfo) -> None:
        """Report video processing complete.

        Args:
            video: Completed video information
        """
        pass

    @abstractmethod
    def report_overall_progress(self, current: int, total: int) -> None:
        """Report overall playlist progress.

        Args:
            current: Current video index
            total: Total number of videos
        """
        pass


class NullProgressReporter(IProgressReporter):
    """Silent progress reporter for headless mode."""

    def report_download_progress(self, percent: float) -> None:
        """No-op download progress."""
        pass

    def report_transcribe_progress(self, percent: float) -> None:
        """No-op transcription progress."""
        pass

    def report_video_complete(self, video: VideoInfo) -> None:
        """No-op video complete."""
        pass

    def report_overall_progress(self, current: int, total: int) -> None:
        """No-op overall progress."""
        pass


class ProgressRenderer(IProgressReporter):
    """Handle all Rich UI rendering logic."""

    def __init__(self, console: Optional[Console] = None):
        """Initialize the progress renderer.

        Args:
            console: Rich console instance (creates new if not provided)
        """
        self.console = console or Console()
        self.progress: Optional[Progress] = None
        self.layout: Optional[Layout] = None
        self.live: Optional[Live] = None
        self.start_time: Optional[float] = None

        # Task IDs
        self.overall_task_id: Optional[int] = None
        self.download_task_id: Optional[int] = None
        self.transcribe_task_id: Optional[int] = None

        # Current state for status display
        self.playlist_title: str = ""
        self.current_video: Optional[VideoInfo] = None
        self.summary: Dict[str, int] = {}
        self.current_index: int = 0
        self.total_videos: int = 0

    def create_progress_bars(self, total_videos: int, completed: int = 0) -> None:
        """Set up Rich Progress with all task bars.

        Args:
            total_videos: Total number of videos to process
            completed: Number of already completed videos
        """
        self.progress = Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeElapsedColumn(),
            TimeRemainingColumn(),
            console=self.console,
            expand=True,
        )

        self.overall_task_id = self.progress.add_task(
            "[cyan]Overall Progress",
            total=total_videos,
            completed=completed,
        )
        self.download_task_id = self.progress.add_task(
            "[green]Downloading",
            total=100,
            visible=False
        )
        self.transcribe_task_id = self.progress.add_task(
            "[blue]Transcribing",
            total=100,
            visible=False
        )

        self.total_videos = total_videos
        self.current_index = completed

    def setup_layout(self) -> Layout:
        """Create and configure the layout for live display.

        Returns:
            Configured Layout instance
        """
        self.layout = Layout()
        self.layout.split_column(
            Layout(name="header", size=3),
            Layout(name="progress", size=5),
            Layout(name="status", size=8),
        )
        return self.layout

    def start_live_display(self) -> Live:
        """Start the live display context.

        Returns:
            Live display context manager
        """
        if not self.layout:
            self.setup_layout()

        self.live = Live(
            self.layout,
            console=self.console,
            refresh_per_second=4
        )
        self.start_time = time.time()
        return self.live

    def update_download_progress(self, percent: float) -> None:
        """Update download progress bar.

        Args:
            percent: Download progress percentage (0-100)
        """
        if self.progress and self.download_task_id is not None:
            self.progress.update(
                self.download_task_id,
                completed=percent,
                visible=True,
                description=f"[green]Downloading ({percent:.1f}%)"
            )

    def update_transcribe_progress(self, percent: float) -> None:
        """Update transcription progress bar.

        Args:
            percent: Transcription progress percentage (0-100)
        """
        if self.progress and self.transcribe_task_id is not None:
            self.progress.update(
                self.transcribe_task_id,
                completed=percent,
                visible=True,
                description=f"[blue]Transcribing ({percent:.1f}%)"
            )

    def update_overall_progress(self, current: int, total: int) -> None:
        """Update overall progress bar.

        Args:
            current: Current video index
            total: Total number of videos
        """
        if self.progress and self.overall_task_id is not None:
            self.progress.update(
                self.overall_task_id,
                completed=current,
                total=total
            )
        self.current_index = current
        self.total_videos = total

    def show_download_start(self) -> None:
        """Show download starting."""
        if self.progress and self.download_task_id is not None:
            self.progress.update(
                self.download_task_id,
                completed=0,
                visible=True,
                description="[green]Starting download..."
            )

    def hide_download_progress(self) -> None:
        """Hide download progress bar."""
        if self.progress and self.download_task_id is not None:
            self.progress.update(
                self.download_task_id,
                completed=100,
                visible=False
            )

    def show_transcribe_start(self) -> None:
        """Show transcription starting."""
        if self.progress and self.transcribe_task_id is not None:
            self.progress.update(
                self.transcribe_task_id,
                completed=0,
                visible=True,
                description="[blue]Transcribing audio..."
            )

    def hide_transcribe_progress(self) -> None:
        """Hide transcription progress bar."""
        if self.progress and self.transcribe_task_id is not None:
            self.progress.update(
                self.transcribe_task_id,
                completed=100,
                visible=False
            )

    def render_header(self, playlist_title: str) -> Panel:
        """Create header panel with playlist information.

        Args:
            playlist_title: Title of the current playlist

        Returns:
            Rich Panel with header information
        """
        self.playlist_title = playlist_title

        elapsed = time.time() - self.start_time if self.start_time else 0
        elapsed_str = time.strftime("%H:%M:%S", time.gmtime(elapsed))

        header_text = f"[bold cyan]{playlist_title}[/bold cyan]  •  [yellow]Elapsed: {elapsed_str}[/yellow]"
        return Panel(header_text, title="🎬 YouTube Transcript AI", style="bold blue")

    def render_status_panel(self, video: Optional[VideoInfo], summary: Dict[str, int]) -> Panel:
        """Create status panel with current information.

        Args:
            video: Current video being processed
            summary: Processing summary statistics

        Returns:
            Rich Panel with status information
        """
        self.current_video = video
        self.summary = summary

        # Create status table
        table = Table.grid(padding=(0, 2))
        table.add_column(style="cyan", justify="right")
        table.add_column(style="white")

        table.add_row(
            "Current Video:",
            f"[bold]{video.title if video else 'None'}[/bold]"
        )
        table.add_row(
            "Status:",
            self._format_status(video.status if video else None)
        )
        table.add_row(
            "Progress:",
            f"{self.current_index + 1}/{self.total_videos}"
        )
        table.add_row("")
        table.add_row("✓ Completed:", f"[green]{summary['completed']}[/green]")
        table.add_row("✗ Failed:", f"[red]{summary['failed']}[/red]")
        table.add_row("⏳ Pending:", f"[yellow]{summary['pending']}[/yellow]")

        return Panel(table, title="📊 Status", border_style="green")

    def update_layout(self, video: Optional[VideoInfo], summary: Dict[str, int]) -> None:
        """Update the entire layout with current state.

        Args:
            video: Current video being processed
            summary: Processing summary statistics
        """
        if not self.layout or not self.progress:
            return

        self.layout["header"].update(self.render_header(self.playlist_title))
        self.layout["progress"].update(self.progress)
        self.layout["status"].update(self.render_status_panel(video, summary))

    def show_summary(self, summary: Dict[str, int]) -> None:
        """Display completion summary.

        Args:
            summary: Processing summary with counts
        """
        self.console.print("\n[bold cyan]Summary:[/bold cyan]")
        self.console.print(f"  Total videos: {summary['total']}")
        self.console.print(f"  [green]Completed: {summary['completed']}[/green]")
        self.console.print(f"  [red]Failed: {summary['failed']}[/red]")
        self.console.print(f"  [yellow]Pending: {summary['pending']}[/yellow]")

    def print_message(self, message: str, style: str = "") -> None:
        """Print a formatted message.

        Args:
            message: Message to print
            style: Rich style string
        """
        if style:
            self.console.print(f"[{style}]{message}[/{style}]")
        else:
            self.console.print(message)

    def print_success(self, message: str) -> None:
        """Print a success message.

        Args:
            message: Success message
        """
        self.console.print(f"[bold green]✓ {message}[/bold green]")

    def print_error(self, message: str) -> None:
        """Print an error message.

        Args:
            message: Error message
        """
        self.console.print(f"[bold red]✗ {message}[/bold red]")

    def print_warning(self, message: str) -> None:
        """Print a warning message.

        Args:
            message: Warning message
        """
        self.console.print(f"[yellow]⚠ {message}[/yellow]")

    def print_info(self, message: str) -> None:
        """Print an info message.

        Args:
            message: Info message
        """
        self.console.print(f"[cyan]ℹ {message}[/cyan]")

    def _format_status(self, status: Optional[VideoStatus]) -> str:
        """Format status with colors and icons.

        Args:
            status: Video status enum

        Returns:
            Formatted status string
        """
        if not status:
            return "[dim]Idle[/dim]"

        status_map = {
            VideoStatus.PENDING: "[yellow]⏳ Pending[/yellow]",
            VideoStatus.DOWNLOADING: "[green]⬇️  Downloading[/green]",
            VideoStatus.TRANSCRIBING: "[blue]🎤 Transcribing[/blue]",
            VideoStatus.COMPLETED: "[green]✓ Completed[/green]",
            VideoStatus.FAILED: "[red]✗ Failed[/red]",
        }
        return status_map.get(status, str(status))

    # IProgressReporter interface implementation
    def report_download_progress(self, percent: float) -> None:
        """Report download progress."""
        self.update_download_progress(percent)

    def report_transcribe_progress(self, percent: float) -> None:
        """Report transcription progress."""
        self.update_transcribe_progress(percent)

    def report_video_complete(self, video: VideoInfo) -> None:
        """Report video processing complete."""
        # This is handled by the overall progress update
        pass

    def report_overall_progress(self, current: int, total: int) -> None:
        """Report overall playlist progress."""
        self.update_overall_progress(current, total)
