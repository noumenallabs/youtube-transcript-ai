"""Main processing orchestrator."""

import logging
from pathlib import Path

from rich.console import Console

from config import settings
from app.downloader import VideoDownloader
from app.transcriber import Transcriber
from app.playlist import PlaylistManager
from app.models import VideoStatus
from app.ui import ProgressRenderer

logger = logging.getLogger(__name__)
console = Console()


class VideoProcessor:
    """Orchestrate video download and transcription."""

    def __init__(
        self,
        downloader: VideoDownloader = None,
        transcriber: Transcriber = None,
        manager: PlaylistManager = None,
        renderer: ProgressRenderer = None,
    ):
        """
        Initialize the processor with dependency injection.

        Args:
            downloader: VideoDownloader instance (creates default if None)
            transcriber: Transcriber instance (creates default if None)
            manager: PlaylistManager instance (creates default if None)
            renderer: ProgressRenderer instance (creates default if None)
        """
        self.downloader = downloader or VideoDownloader()
        self.transcriber = transcriber or Transcriber()
        self.manager = manager or PlaylistManager()
        self.renderer = renderer or ProgressRenderer(console)

    def process_playlist(self, playlist_url: str) -> None:
        """
        Process entire playlist.

        Args:
            playlist_url: YouTube playlist URL
        """
        try:
            # Get playlist info
            self.renderer.print_info("Fetching playlist information...")
            playlist = self.downloader.get_playlist_info(playlist_url)

            self.renderer.print_success(f"Found: {playlist.title}")
            self.renderer.print_success(f"Videos: {playlist.total_videos}")

            # Save to state
            self.manager.state.current_playlist = playlist
            self.manager.state.current_video_index = 0
            self.manager.save_state()

            # Process videos
            self._process_videos()

        except Exception as e:
            self.renderer.print_error(f"Error: {e}")
            logger.error(f"Failed to process playlist: {e}", exc_info=True)
            raise

    def resume(self) -> None:
        """Resume interrupted processing."""
        if not self.manager.state.current_playlist:
            self.renderer.print_warning("No playlist to resume.")
            return

        self.renderer.print_info("Resuming playlist processing...")
        self._process_videos()

    def _process_videos(self) -> None:
        """Process videos in the playlist."""
        if self.manager.is_complete():
            self.renderer.print_success("All videos processed!")
            summary = self.manager.get_summary()
            self.renderer.show_summary(summary)
            return

        # Setup progress renderer
        current, total = self.manager.get_progress()
        self.renderer.create_progress_bars(total, current)
        self.renderer.setup_layout()

        playlist_title = self.manager.state.current_playlist.title if self.manager.state.current_playlist else ""
        self.renderer.playlist_title = playlist_title

        with self.renderer.start_live_display():
            while not self.manager.is_complete():
                video = self.manager.get_current_video()
                if not video:
                    break

                # Update display
                summary = self.manager.get_summary()
                self.renderer.update_layout(video, summary)

                # Skip if already completed
                if video.status == VideoStatus.COMPLETED:
                    self.manager.move_to_next_video()
                    current, total = self.manager.get_progress()
                    self.renderer.update_overall_progress(current, total)
                    continue

                # Skip if failed and no retries left
                if (
                    video.status == VideoStatus.FAILED
                    and not self.manager.can_retry(video)
                ):
                    self.manager.move_to_next_video()
                    current, total = self.manager.get_progress()
                    self.renderer.update_overall_progress(current, total)
                    continue

                # Process video
                try:
                    self._process_single_video_live(video)
                    current, total = self.manager.get_progress()
                    self.renderer.update_overall_progress(current, total)
                except Exception as e:
                    logger.error(f"Failed to process video {video.title}: {e}")
                    self.manager.mark_video_failed(str(e))
                    current, total = self.manager.get_progress()
                    self.renderer.update_overall_progress(current, total)

                # Move to next
                self.manager.move_to_next_video()

        self.renderer.print_success("Processing complete!")
        summary = self.manager.get_summary()
        self.renderer.show_summary(summary)

    def _process_single_video_live(self, video) -> None:
        """
        Process a single video with live progress updates.

        Args:
            video: VideoInfo object
        """
        audio_path: Path | None = None

        def download_progress_callback(d):
            """Callback for download progress updates."""
            if d['status'] == 'downloading':
                # Calculate percentage
                if d.get('total_bytes'):
                    downloaded = d.get('downloaded_bytes', 0)
                    total = d['total_bytes']
                    percent = (downloaded / total) * 100
                elif d.get('total_bytes_estimate'):
                    downloaded = d.get('downloaded_bytes', 0)
                    total = d['total_bytes_estimate']
                    percent = (downloaded / total) * 100
                else:
                    # Use fragment info if available
                    if d.get('fragment_index') and d.get('fragment_count'):
                        percent = (d['fragment_index'] / d['fragment_count']) * 100
                    else:
                        percent = 0

                # Update progress bar
                self.renderer.update_download_progress(percent)
            elif d['status'] == 'finished':
                self.renderer.update_download_progress(100)

        try:
            # Download audio
            self.manager.mark_video_status(VideoStatus.DOWNLOADING)
            self.renderer.show_download_start()
            summary = self.manager.get_summary()
            self.renderer.update_layout(video, summary)

            audio_path = self.downloader.download_audio(video, progress_callback=download_progress_callback)

            self.renderer.hide_download_progress()

            # Transcribe
            self.manager.mark_video_status(VideoStatus.TRANSCRIBING)
            self.renderer.show_transcribe_start()
            summary = self.manager.get_summary()
            self.renderer.update_layout(video, summary)

            def transcribe_progress_callback(percent):
                """Callback for transcription progress updates."""
                self.renderer.update_transcribe_progress(percent)

            transcript_path = self.transcriber.transcribe(audio_path, video, progress_callback=transcribe_progress_callback)

            self.renderer.hide_transcribe_progress()

            # Mark completed
            self.manager.mark_video_completed(transcript_path)

        finally:
            # Cleanup audio file
            if audio_path and audio_path.exists():
                if settings.DELETE_AUDIO_AFTER_TRANSCRIPTION:
                    audio_path.unlink()
                    logger.info(f"Deleted audio file: {audio_path}")


    def get_status(self) -> None:
        """Print current status."""
        if not self.manager.state.current_playlist:
            self.renderer.print_warning("No active playlist.")
            return

        playlist = self.manager.state.current_playlist
        self.renderer.print_info(f"Playlist: {playlist.title}")

        current, total = self.manager.get_progress()
        self.renderer.print_info(f"Progress: {current}/{total}")

        video = self.manager.get_current_video()
        if video:
            self.renderer.print_info(f"Current video: {video.title}")
            self.renderer.print_info(f"Status: {video.status.value}")

        summary = self.manager.get_summary()
        self.renderer.show_summary(summary)

    def reset(self) -> None:
        """Reset state."""
        self.manager.reset()
        self.renderer.print_success("State reset successfully.")

    def retry_failed(self) -> None:
        """Retry only failed videos."""
        if not self.manager.state.current_playlist:
            self.renderer.print_warning("No playlist to retry.")
            return

        # Reset failed videos to pending
        failed_count = 0
        for video in self.manager.state.current_playlist.videos:
            if video.status == VideoStatus.FAILED:
                video.status = VideoStatus.PENDING
                video.error = None
                video.retry_count = 0
                failed_count += 1

        if failed_count == 0:
            self.renderer.print_success("No failed videos to retry.")
            return

        self.renderer.print_info(f"Retrying {failed_count} failed videos...")
        self.manager.save_state()

        # Reset index to start from beginning
        self.manager.state.current_video_index = 0
        self.manager.save_state()

        # Process videos (will skip completed)
        self._process_videos()
