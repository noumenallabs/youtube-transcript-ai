"""YouTube video downloader using yt-dlp."""

import logging
from pathlib import Path
from typing import Optional

import yt_dlp

from config import settings
from app.models import VideoInfo, PlaylistInfo

logger = logging.getLogger(__name__)


class VideoDownloader:
    """Download videos from YouTube using yt-dlp."""

    def __init__(self):
        """Initialize the downloader."""
        self.temp_dir = settings.TEMP_DIR
        self.temp_dir.mkdir(parents=True, exist_ok=True)

    def get_playlist_info(self, url: str) -> PlaylistInfo:
        """
        Extract playlist information without downloading.

        Args:
            url: YouTube playlist URL

        Returns:
            PlaylistInfo object with video metadata

        Raises:
            Exception: If playlist extraction fails
        """
        # Remove shell escape characters (backslashes before ? and =)
        # This handles URLs that were auto-escaped by shells like zsh
        url = url.replace("\\?", "?").replace("\\=", "=")

        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": True,  # Don't download, just get metadata
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                logger.info(f"Extracting info from: {url}")
                info = ydl.extract_info(url, download=False)

                # Handle both single videos and playlists
                if "entries" not in info:
                    # Single video - wrap it as a playlist with one video
                    logger.info("Single video detected, treating as single-item playlist")
                    video = VideoInfo(
                        id=info["id"],
                        title=self._sanitize_filename(info["title"]),
                        url=url,
                        duration=info.get("duration"),
                    )

                    playlist = PlaylistInfo(
                        id=info["id"],
                        title=self._sanitize_filename(info["title"]),
                        url=url,
                        total_videos=1,
                        videos=[video],
                    )

                    logger.info(f"Single video: {playlist.title}")
                    return playlist

                # Playlist with multiple videos
                videos = []
                for entry in info["entries"]:
                    if entry is None:  # Skip unavailable videos
                        continue

                    video = VideoInfo(
                        id=entry["id"],
                        title=self._sanitize_filename(entry["title"]),
                        url=entry["url"],
                        duration=entry.get("duration"),
                    )
                    videos.append(video)

                playlist = PlaylistInfo(
                    id=info["id"],
                    title=self._sanitize_filename(info["title"]),
                    url=url,
                    total_videos=len(videos),
                    videos=videos,
                )

                logger.info(
                    f"Found playlist: {playlist.title} with {playlist.total_videos} videos"
                )
                return playlist

        except Exception as e:
            logger.error(f"Failed to extract playlist info: {e}")
            raise

    def download_audio(self, video: VideoInfo, progress_callback=None) -> Path:
        """
        Download audio from a YouTube video.

        Args:
            video: VideoInfo object
            progress_callback: Optional callback function(progress_dict)

        Returns:
            Path to the downloaded audio file

        Raises:
            Exception: If download fails
        """
        output_path = self.temp_dir / f"audio_{video.id}.{settings.AUDIO_FORMAT}"

        def progress_hook(d):
            """Hook to capture download progress."""
            if progress_callback:
                progress_callback(d)

        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": str(output_path.with_suffix("")),
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": settings.AUDIO_FORMAT,
                    "preferredquality": settings.AUDIO_QUALITY,
                }
            ],
            "progress_hooks": [progress_hook],
            "quiet": True,
            "no_warnings": True,
        }

        try:
            logger.info(f"Downloading audio for: {video.title}")
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([video.url])

            if not output_path.exists():
                raise FileNotFoundError(f"Downloaded file not found: {output_path}")

            logger.info(f"Audio downloaded to: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Failed to download audio for {video.title}: {e}")
            raise

    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        """
        Sanitize filename by removing invalid characters.

        Args:
            filename: Original filename

        Returns:
            Sanitized filename
        """
        # Remove or replace invalid characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, "_")

        # Limit length
        max_length = 200
        if len(filename) > max_length:
            filename = filename[:max_length]

        return filename.strip()
