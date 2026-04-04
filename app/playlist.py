"""Playlist manager for state persistence and processing coordination."""

import json
import logging
from collections import Counter
from pathlib import Path
from typing import Optional

from config import settings
from app.models import AppState, VideoInfo, VideoStatus

logger = logging.getLogger(__name__)


class PlaylistManager:
    """Manage playlist processing state."""

    def __init__(self, state_file: Optional[Path] = None):
        """
        Initialize the playlist manager.

        Args:
            state_file: Path to state file (defaults to config setting)
        """
        self.state_file = state_file or settings.STATE_FILE
        self.state: AppState = self._load_state()

    def _load_state(self) -> AppState:
        """
        Load state from file.

        Returns:
            AppState object
        """
        if not self.state_file.exists():
            logger.info("No existing state found, starting fresh")
            return AppState()

        try:
            with open(self.state_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                state = AppState(**data)
                logger.info(f"Loaded state from: {self.state_file}")
                return state
        except Exception as e:
            logger.warning(f"Failed to load state file: {e}. Starting fresh.")
            return AppState()

    def save_state(self) -> None:
        """Save current state to file."""
        try:
            with open(self.state_file, "w", encoding="utf-8") as f:
                json.dump(self.state.model_dump(), f, indent=2, default=str)
            logger.debug("State saved successfully")
        except Exception as e:
            logger.error(f"Failed to save state: {e}")

    def get_current_video(self) -> Optional[VideoInfo]:
        """Get the currently processing video."""
        return self.state.get_current_video()

    def mark_video_status(self, status: VideoStatus, error: Optional[str] = None) -> None:
        """
        Update status of current video.

        Args:
            status: New status
            error: Error message if status is FAILED
        """
        video = self.get_current_video()
        if video:
            video.status = status
            if error:
                video.error = error
            self.save_state()

    def mark_video_completed(self, transcript_path: Path) -> None:
        """
        Mark current video as completed.

        Args:
            transcript_path: Path to transcript directory
        """
        video = self.get_current_video()
        if video:
            video.status = VideoStatus.COMPLETED
            video.transcript_path = transcript_path
            self.save_state()

    def mark_video_failed(self, error: str) -> None:
        """
        Mark current video as failed.

        Args:
            error: Error message
        """
        video = self.get_current_video()
        if video:
            video.status = VideoStatus.FAILED
            video.error = error
            video.retry_count += 1
            self.save_state()

    def move_to_next_video(self) -> bool:
        """
        Move to the next video in the playlist.

        Returns:
            True if there are more videos, False otherwise
        """
        has_more = self.state.move_to_next_video()
        self.save_state()
        return has_more

    def is_complete(self) -> bool:
        """Check if all videos have been processed."""
        return self.state.is_complete()

    def get_progress(self) -> tuple[int, int]:
        """
        Get current progress.

        Returns:
            Tuple of (current_index, total_videos)
        """
        if not self.state.current_playlist:
            return (0, 0)
        return (
            self.state.current_video_index,
            self.state.current_playlist.total_videos,
        )

    def get_summary(self) -> dict:
        """
        Get processing summary.

        Returns:
            Dictionary with statistics
        """
        if not self.state.current_playlist:
            return {
                "total": 0,
                "completed": 0,
                "failed": 0,
                "pending": 0,
            }

        videos = self.state.current_playlist.videos
        status_counts = Counter(v.status for v in videos)

        return {
            "total": len(videos),
            "completed": status_counts[VideoStatus.COMPLETED],
            "failed": status_counts[VideoStatus.FAILED],
            "pending": status_counts[VideoStatus.PENDING],
        }

    def reset(self) -> None:
        """Reset state and delete state file."""
        self.state = AppState()
        if self.state_file.exists():
            self.state_file.unlink()
            logger.info("State reset successfully")

    def can_retry(self, video: VideoInfo) -> bool:
        """
        Check if video can be retried.

        Args:
            video: VideoInfo object

        Returns:
            True if retry is allowed
        """
        return video.retry_count < settings.MAX_RETRIES
