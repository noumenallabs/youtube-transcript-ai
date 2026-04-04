"""Pure business logic for video processing workflow.

This module contains UI-agnostic business logic extracted from VideoProcessor.
It uses callbacks for progress updates and error handling, making it easy to test
and reuse in different contexts (CLI, API, headless mode, etc.).
"""

import logging
from pathlib import Path
from typing import Optional, Protocol

from config import settings
from app.downloader import VideoDownloader
from app.transcriber import Transcriber
from app.playlist import PlaylistManager
from app.models import VideoInfo, VideoStatus, PlaylistInfo

logger = logging.getLogger(__name__)


class WorkflowCallbacks(Protocol):
    """Callback interface for workflow events.

    This protocol defines the interface that UI layers must implement
    to receive progress updates and notifications from the workflow.
    """

    def on_playlist_fetched(self, playlist: PlaylistInfo) -> None:
        """Called when playlist information is fetched.

        Args:
            playlist: The fetched playlist information
        """
        ...

    def on_video_start(self, video: VideoInfo, current: int, total: int) -> None:
        """Called when starting to process a video.

        Args:
            video: Video being processed
            current: Current video index (0-based)
            total: Total number of videos
        """
        ...

    def on_download_start(self, video: VideoInfo) -> None:
        """Called when download starts.

        Args:
            video: Video being downloaded
        """
        ...

    def on_download_progress(self, percent: float) -> None:
        """Called during download with progress updates.

        Args:
            percent: Download progress (0-100)
        """
        ...

    def on_download_complete(self, video: VideoInfo, audio_path: Path) -> None:
        """Called when download completes.

        Args:
            video: Video that was downloaded
            audio_path: Path to downloaded audio file
        """
        ...

    def on_transcribe_start(self, video: VideoInfo) -> None:
        """Called when transcription starts.

        Args:
            video: Video being transcribed
        """
        ...

    def on_transcribe_progress(self, percent: float) -> None:
        """Called during transcription with progress updates.

        Args:
            percent: Transcription progress (0-100)
        """
        ...

    def on_transcribe_complete(self, video: VideoInfo, transcript_path: Path) -> None:
        """Called when transcription completes.

        Args:
            video: Video that was transcribed
            transcript_path: Path to transcript directory
        """
        ...

    def on_video_complete(self, video: VideoInfo) -> None:
        """Called when a video is fully processed.

        Args:
            video: Video that completed processing
        """
        ...

    def on_video_failed(self, video: VideoInfo, error: Exception) -> None:
        """Called when a video fails processing.

        Args:
            video: Video that failed
            error: The exception that occurred
        """
        ...

    def on_video_skipped(self, video: VideoInfo, reason: str) -> None:
        """Called when a video is skipped.

        Args:
            video: Video that was skipped
            reason: Reason for skipping
        """
        ...

    def on_workflow_complete(self, summary: dict) -> None:
        """Called when entire workflow completes.

        Args:
            summary: Processing summary statistics
        """
        ...

    def on_error(self, error: Exception) -> None:
        """Called when a critical error occurs.

        Args:
            error: The exception that occurred
        """
        ...


class VideoWorkflow:
    """Pure business logic for video processing workflow.

    This class handles the orchestration of video downloading and transcription
    without any UI dependencies. Progress updates are communicated via callbacks.
    """

    def __init__(
        self,
        downloader: Optional[VideoDownloader] = None,
        transcriber: Optional[Transcriber] = None,
        manager: Optional[PlaylistManager] = None,
    ):
        """Initialize the workflow.

        Args:
            downloader: Video downloader instance (creates new if None)
            transcriber: Transcriber instance (creates new if None)
            manager: Playlist manager instance (creates new if None)
        """
        self.downloader = downloader or VideoDownloader()
        self.transcriber = transcriber or Transcriber()
        self.manager = manager or PlaylistManager()

    def process_playlist(
        self, playlist_url: str, callbacks: WorkflowCallbacks
    ) -> None:
        """Process entire playlist.

        Args:
            playlist_url: YouTube playlist URL
            callbacks: Callback implementation for progress updates

        Raises:
            Exception: On fatal errors during processing
        """
        try:
            # Get playlist info
            playlist = self.downloader.get_playlist_info(playlist_url)
            callbacks.on_playlist_fetched(playlist)

            # Save to state
            self.manager.state.current_playlist = playlist
            self.manager.state.current_video_index = 0
            self.manager.save_state()

            # Process videos
            self._process_videos(callbacks)

        except Exception as e:
            logger.error(f"Failed to process playlist: {e}", exc_info=True)
            callbacks.on_error(e)
            raise

    def resume(self, callbacks: WorkflowCallbacks) -> bool:
        """Resume interrupted processing.

        Args:
            callbacks: Callback implementation for progress updates

        Returns:
            True if there was a playlist to resume, False otherwise
        """
        if not self.manager.state.current_playlist:
            return False

        self._process_videos(callbacks)
        return True

    def retry_failed(self, callbacks: WorkflowCallbacks) -> int:
        """Retry only failed videos.

        Args:
            callbacks: Callback implementation for progress updates

        Returns:
            Number of failed videos that were reset for retry
        """
        if not self.manager.state.current_playlist:
            return 0

        # Reset failed videos to pending
        failed_count = 0
        for video in self.manager.state.current_playlist.videos:
            if video.status == VideoStatus.FAILED:
                video.status = VideoStatus.PENDING
                video.error = None
                video.retry_count = 0
                failed_count += 1

        if failed_count > 0:
            self.manager.save_state()
            # Reset index to start from beginning
            self.manager.state.current_video_index = 0
            self.manager.save_state()
            # Process videos (will skip completed)
            self._process_videos(callbacks)

        return failed_count

    def _process_videos(self, callbacks: WorkflowCallbacks) -> None:
        """Process videos in the playlist.

        Args:
            callbacks: Callback implementation for progress updates
        """
        if self.manager.is_complete():
            summary = self.manager.get_summary()
            callbacks.on_workflow_complete(summary)
            return

        while not self.manager.is_complete():
            video = self.manager.get_current_video()
            if not video:
                break

            current, total = self.manager.get_progress()
            callbacks.on_video_start(video, current, total)

            # Skip if already completed
            if video.status == VideoStatus.COMPLETED:
                callbacks.on_video_skipped(video, "Already completed")
                self.manager.move_to_next_video()
                continue

            # Skip if failed and no retries left
            if (
                video.status == VideoStatus.FAILED
                and not self.manager.can_retry(video)
            ):
                callbacks.on_video_skipped(
                    video, f"Failed with no retries left (tried {video.retry_count} times)"
                )
                self.manager.move_to_next_video()
                continue

            # Process video
            try:
                self._process_single_video(video, callbacks)
                callbacks.on_video_complete(video)
            except Exception as e:
                logger.error(f"Failed to process video {video.title}: {e}")
                self.manager.mark_video_failed(str(e))
                callbacks.on_video_failed(video, e)

            # Move to next
            self.manager.move_to_next_video()

        # Workflow complete
        summary = self.manager.get_summary()
        callbacks.on_workflow_complete(summary)

    def _process_single_video(
        self, video: VideoInfo, callbacks: WorkflowCallbacks
    ) -> None:
        """Process a single video (download + transcribe).

        Args:
            video: VideoInfo object
            callbacks: Callback implementation for progress updates

        Raises:
            Exception: On errors during processing
        """
        audio_path: Optional[Path] = None

        def download_progress_callback(d):
            """Internal callback for download progress."""
            if d["status"] == "downloading":
                # Calculate percentage
                percent = 0.0
                if d.get("total_bytes"):
                    downloaded = d.get("downloaded_bytes", 0)
                    total = d["total_bytes"]
                    percent = (downloaded / total) * 100
                elif d.get("total_bytes_estimate"):
                    downloaded = d.get("downloaded_bytes", 0)
                    total = d["total_bytes_estimate"]
                    percent = (downloaded / total) * 100
                elif d.get("fragment_index") and d.get("fragment_count"):
                    # Use fragment info if available
                    percent = (d["fragment_index"] / d["fragment_count"]) * 100

                callbacks.on_download_progress(percent)
            elif d["status"] == "finished":
                callbacks.on_download_progress(100.0)

        def transcribe_progress_callback(percent: float):
            """Internal callback for transcription progress."""
            callbacks.on_transcribe_progress(percent)

        try:
            # Download audio
            self.manager.mark_video_status(VideoStatus.DOWNLOADING)
            callbacks.on_download_start(video)

            audio_path = self.downloader.download_audio(
                video, progress_callback=download_progress_callback
            )

            callbacks.on_download_complete(video, audio_path)

            # Transcribe
            self.manager.mark_video_status(VideoStatus.TRANSCRIBING)
            callbacks.on_transcribe_start(video)

            transcript_path = self.transcriber.transcribe(
                audio_path, video, progress_callback=transcribe_progress_callback
            )

            callbacks.on_transcribe_complete(video, transcript_path)

            # Mark completed
            self.manager.mark_video_completed(transcript_path)

        finally:
            # Cleanup audio file
            if audio_path and audio_path.exists():
                if settings.DELETE_AUDIO_AFTER_TRANSCRIPTION:
                    audio_path.unlink()
                    logger.info(f"Deleted audio file: {audio_path}")

    def get_state_summary(self) -> dict:
        """Get current state summary.

        Returns:
            Dictionary with current state information
        """
        summary = self.manager.get_summary()
        current, total = self.manager.get_progress()
        current_video = self.manager.get_current_video()

        return {
            "playlist": (
                {
                    "title": self.manager.state.current_playlist.title,
                    "url": self.manager.state.current_playlist.url,
                    "total_videos": self.manager.state.current_playlist.total_videos,
                }
                if self.manager.state.current_playlist
                else None
            ),
            "current_video": (
                {
                    "title": current_video.title,
                    "status": current_video.status.value,
                    "error": current_video.error,
                }
                if current_video
                else None
            ),
            "progress": {"current": current, "total": total},
            "summary": summary,
        }

    def reset(self) -> None:
        """Reset state and delete state file."""
        self.manager.reset()
