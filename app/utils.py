"""Utility functions."""

import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def cleanup_file(file_path: Path, ignore_errors: bool = True) -> bool:
    """
    Delete a file safely.

    Args:
        file_path: Path to file to delete
        ignore_errors: Don't raise exceptions on errors

    Returns:
        True if file was deleted, False otherwise
    """
    try:
        if file_path.exists():
            file_path.unlink()
            logger.debug(f"Deleted file: {file_path}")
            return True
        return False
    except Exception as e:
        logger.error(f"Failed to delete {file_path}: {e}")
        if not ignore_errors:
            raise
        return False


def cleanup_directory(directory: Path, ignore_errors: bool = True) -> bool:
    """
    Delete a directory and all its contents.

    Args:
        directory: Path to directory
        ignore_errors: Don't raise exceptions on errors

    Returns:
        True if directory was deleted, False otherwise
    """
    try:
        if directory.exists() and directory.is_dir():
            import shutil

            shutil.rmtree(directory)
            logger.debug(f"Deleted directory: {directory}")
            return True
        return False
    except Exception as e:
        logger.error(f"Failed to delete directory {directory}: {e}")
        if not ignore_errors:
            raise
        return False


def format_duration(seconds: Optional[int]) -> str:
    """
    Format duration in seconds to human-readable string.

    Args:
        seconds: Duration in seconds

    Returns:
        Formatted string (HH:MM:SS)
    """
    if seconds is None:
        return "Unknown"

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def get_file_size_mb(file_path: Path) -> float:
    """
    Get file size in MB.

    Args:
        file_path: Path to file

    Returns:
        File size in MB
    """
    if not file_path.exists():
        return 0.0

    size_bytes = file_path.stat().st_size
    return size_bytes / (1024 * 1024)
