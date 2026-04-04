"""Data models for the application."""

from enum import Enum
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field


class VideoStatus(str, Enum):
    """Status of video processing."""

    PENDING = "pending"
    DOWNLOADING = "downloading"
    TRANSCRIBING = "transcribing"
    COMPLETED = "completed"
    FAILED = "failed"


class VideoInfo(BaseModel):
    """Information about a YouTube video."""

    id: str
    title: str
    url: str
    duration: Optional[int] = None  # seconds
    status: VideoStatus = VideoStatus.PENDING
    error: Optional[str] = None
    audio_path: Optional[Path] = None
    transcript_path: Optional[Path] = None
    retry_count: int = 0


class PlaylistInfo(BaseModel):
    """Information about a YouTube playlist."""

    id: str
    title: str
    url: str
    total_videos: int
    videos: list[VideoInfo] = Field(default_factory=list)


class AppState(BaseModel):
    """Application state for persistence."""

    current_playlist: Optional[PlaylistInfo] = None
    current_video_index: int = 0

    def get_current_video(self) -> Optional[VideoInfo]:
        """Get the currently processing video."""
        if not self.current_playlist or self.current_video_index >= len(
            self.current_playlist.videos
        ):
            return None
        return self.current_playlist.videos[self.current_video_index]

    def move_to_next_video(self) -> bool:
        """Move to the next video. Returns True if there are more videos."""
        self.current_video_index += 1
        if not self.current_playlist:
            return False
        return self.current_video_index < len(self.current_playlist.videos)

    def is_complete(self) -> bool:
        """Check if all videos have been processed."""
        if not self.current_playlist:
            return True
        return self.current_video_index >= len(self.current_playlist.videos)
